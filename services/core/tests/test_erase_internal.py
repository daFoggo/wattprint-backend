"""Energy and copilot erase (M3.2): idempotent through the Idempotency-Key, service key only."""

import asyncio
import uuid

from sqlalchemy import text

from app.database import SessionLocal
from app.modules.energy.routes import internal as energy_internal

SVC = {"x-service-key": "svc-key"}
ENERGY = "/api/v1/internal/energy/users/{}/erase"
COPILOT = "/api/v1/internal/copilot/users/{}/erase"
HOME = "SELECT count(*) FROM public.tb_home WHERE id = :h"
MARK = "SELECT count(*) FROM public.tb_erased_home WHERE home_id = :h AND before IS NULL"
STATUS = "SELECT status FROM public.tb_idempotency WHERE key = :k"
COUNTS = (
    "SELECT (SELECT count(*) FROM public.tb_watch WHERE user_id = :u) + "
    "(SELECT count(*) FROM public.tb_savings_plan WHERE user_id = :u) + "
    "(SELECT count(*) FROM public.tb_alert_feedback WHERE user_id = :u) + "
    "(SELECT count(*) FROM public.tb_suggestion_feedback WHERE user_id = :u)"
)


async def scalar(sql: str, **params):
    async with SessionLocal() as s:
        return await s.scalar(text(sql), params)


async def run(sql: str, **params):
    async with SessionLocal() as s, s.begin():
        await s.execute(text(sql), params)


def erase(client, url, user_id, key=None, *, home_id=None, owner_alone=False, headers=SVC):
    headers = dict(headers) | ({"idempotency-key": key} if key else {})
    body = {"home_id": str(home_id) if home_id else None, "owner_alone": owner_alone}
    return client.post(url.format(user_id), headers=headers, json=body)


async def _user_rows(user_id, home_id):
    """One of each energy-side row of this user in this home."""
    async with SessionLocal() as s, s.begin():
        p = {"u": user_id, "h": home_id}
        await s.execute(
            text(
                "INSERT INTO public.tb_watch (user_id, home_id, metric, label, op, threshold, "
                "every_s, ends_at) VALUES (:u, :h, 'bill_vnd', 'w', 'gt', 1, 3600, "
                "now() + interval '1 day')"
            ),
            p,
        )
        await s.execute(
            text(
                "INSERT INTO public.tb_savings_plan (user_id, home_id, start_on, end_on, "
                "model_version, forecast_kwh, actions) "
                "VALUES (:u, :h, current_date, current_date, 'v', 1, '[]')"
            ),
            p,
        )
        alert = await s.scalar(
            text(
                "INSERT INTO public.tb_alert (home_id, kind, severity, ts, dedup_key) "
                "VALUES (:h, 'standby_high', 'info', now(), :k) RETURNING id"
            ),
            {"h": home_id, "k": str(uuid.uuid4())},
        )
        await s.execute(
            text(
                "INSERT INTO public.tb_alert_feedback (alert_id, user_id, home_id, kind, verdict) "
                "VALUES (:a, :u, :h, 'standby_high', 'useful')"
            ),
            {"a": alert, **p},
        )
        sug = await s.scalar(
            text(
                "INSERT INTO public.tb_suggestion (home_id, kind, title, body) "
                "VALUES (:h, 'k', 't', 'b') RETURNING id"
            ),
            {"h": home_id},
        )
        await s.execute(
            text(
                "INSERT INTO public.tb_suggestion_feedback (suggestion_id, user_id, action) "
                "VALUES (:s, :u, 'accept')"
            ),
            {"s": sug, "u": user_id},
        )


async def test_a_call_needs_the_service_key_and_an_idempotency_key(client):
    user = uuid.uuid4()
    for url in (ENERGY, COPILOT):
        assert (await erase(client, url, user, "k", headers={})).status_code == 403
        assert (await erase(client, url, user, None)).status_code == 422


async def test_energy_erase_removes_the_users_rows_once(client, make_member):
    me, other = await make_member(), await make_member()
    await _user_rows(me.user_id, me.home_id)
    await _user_rows(other.user_id, other.home_id)
    key = f"{uuid.uuid4()}:energy"

    r = await erase(client, ENERGY, me.user_id, key, home_id=me.home_id)
    assert (r.status_code, r.json()) == (202, {"status": "running"})
    assert await scalar(COUNTS, u=me.user_id) == 0
    assert await scalar(COUNTS, u=other.user_id) == 4
    assert await scalar(HOME, h=me.home_id) == 1  # not owner_alone: the home stays
    assert await scalar(MARK, h=me.home_id) == 0

    again = await erase(client, ENERGY, me.user_id, key, home_id=me.home_id)
    assert (again.status_code, again.json()) == (200, {"status": "done"})
    assert await scalar(STATUS, k=key) == "done"


async def test_owner_alone_erases_the_home_and_leaves_a_mark(client, make_member):
    owner, other = await make_member(), await make_member()
    await run(
        "INSERT INTO public.tb_series (home_id, kind, metric, unit) "
        "VALUES (:h, 'main', 'power_w', 'W')",
        h=owner.home_id,
    )
    key = f"{uuid.uuid4()}:energy"
    args = {"home_id": owner.home_id, "owner_alone": True}

    r = await erase(client, ENERGY, owner.user_id, key, **args)

    assert r.status_code == 202
    assert await scalar(HOME, h=owner.home_id) == 0
    series = "SELECT count(*) FROM public.tb_series WHERE home_id = :h"
    assert await scalar(series, h=owner.home_id) == 0
    assert await scalar(MARK, h=owner.home_id) == 1
    assert await scalar(HOME, h=other.home_id) == 1
    # The same key answers done; a fresh key on the gone home is no error and no second mark.
    assert (await erase(client, ENERGY, owner.user_id, key, **args)).status_code == 200
    fresh = await erase(client, ENERGY, owner.user_id, f"{uuid.uuid4()}:energy", **args)
    assert fresh.status_code == 202
    assert await scalar(MARK, h=owner.home_id) == 1
    await run("DELETE FROM public.tb_erased_home WHERE home_id = :h", h=owner.home_id)


async def test_a_second_call_while_the_first_runs_sees_running(client, make_member, monkeypatch):
    me = await make_member()
    hold, started = asyncio.Event(), asyncio.Event()
    real = energy_internal.erase_energy

    async def slow(*a):
        started.set()
        await hold.wait()
        await real(*a)

    monkeypatch.setattr(energy_internal, "erase_energy", slow)
    key = f"{uuid.uuid4()}:energy"
    first = asyncio.create_task(erase(client, ENERGY, me.user_id, key))
    await asyncio.wait_for(started.wait(), 5)

    second = await erase(client, ENERGY, me.user_id, key)
    assert (second.status_code, second.json()) == (202, {"status": "running"})

    hold.set()
    assert (await first).status_code == 202
    assert (await erase(client, ENERGY, me.user_id, key)).json() == {"status": "done"}


async def test_a_failed_run_is_retried_by_the_same_key(client, make_member, monkeypatch):
    me = await make_member()
    real = energy_internal.erase_energy

    async def boom(*a):
        raise RuntimeError("db down")

    monkeypatch.setattr(energy_internal, "erase_energy", boom)
    key = f"{uuid.uuid4()}:energy"
    assert (await erase(client, ENERGY, me.user_id, key)).status_code == 202
    assert await scalar(STATUS, k=key) == "failed"

    monkeypatch.setattr(energy_internal, "erase_energy", real)
    await _user_rows(me.user_id, me.home_id)
    assert (await erase(client, ENERGY, me.user_id, key)).status_code == 202
    assert await scalar(COUNTS, u=me.user_id) == 0
    assert (await erase(client, ENERGY, me.user_id, key)).status_code == 200


async def _conversation(user_id, home_id):
    async with SessionLocal() as s, s.begin():
        c = await s.scalar(
            text("INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u) RETURNING id"),
            {"h": home_id, "u": user_id},
        )
        await s.execute(
            text(
                "INSERT INTO ai.ai_message (conversation_id, role, content) "
                "VALUES (:c, 'user', 'hi')"
            ),
            {"c": c},
        )


async def test_copilot_erase_takes_every_home_of_the_user_and_their_outbound_log(
    client, make_member
):
    me, other = await make_member(), await make_member()
    async with SessionLocal() as s, s.begin():
        second_home = await s.scalar(
            text("INSERT INTO public.tb_home (name) VALUES ('2') RETURNING id")
        )
    for h in (me.home_id, second_home):
        await _conversation(me.user_id, h)
    await _conversation(other.user_id, other.home_id)
    for u in (me.user_id, other.user_id):
        await run(
            "INSERT INTO public.tb_outbound_log (user_id, party, purpose, data) "
            "VALUES (:u, 'llm', 'wappi', ARRAY['x'])",
            u=u,
        )
    key = f"{uuid.uuid4()}:copilot"

    r = await erase(client, COPILOT, me.user_id, key)
    assert (r.status_code, r.json()) == (200, {"status": "done"})
    mine = "SELECT count(*) FROM ai.ai_conversation WHERE user_id = :u"
    assert (await scalar(mine, u=me.user_id), await scalar(mine, u=other.user_id)) == (0, 1)
    msgs = (
        "SELECT count(*) FROM ai.ai_message m JOIN ai.ai_conversation c "
        "ON c.id = m.conversation_id WHERE c.user_id = :u"
    )
    assert await scalar(msgs, u=other.user_id) == 1
    log = "SELECT count(*) FROM public.tb_outbound_log WHERE user_id = :u"
    assert (await scalar(log, u=me.user_id), await scalar(log, u=other.user_id)) == (0, 1)

    again = await erase(client, COPILOT, me.user_id, key)
    assert (again.status_code, again.json()) == (200, {"status": "done"})
    await run("DELETE FROM public.tb_home WHERE name = '2'")
    await run("DELETE FROM public.tb_outbound_log WHERE user_id = :u", u=other.user_id)
