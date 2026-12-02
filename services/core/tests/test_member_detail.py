import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from wattprint_common.events import emit

from app.config import settings
from app.database import SessionLocal

# The account service owns the membership rows and emits account.member.* when they change; these
# tests do what it does (SQL plus the event) and check what core's routes and consumers make of it.
PERIOD = {
    "since": (datetime.now(UTC) - timedelta(hours=2)).isoformat(),
    "until": datetime.now(UTC).isoformat(),
}


async def set_detail(member, detail):
    async with SessionLocal() as s, s.begin():
        cut = await s.scalar(
            text(
                "UPDATE public.tb_home_member SET detail = :d WHERE home_id = :h AND user_id = :u "
                "AND detail <> :d RETURNING 1"
            ),
            {"d": detail, "h": member.home_id, "u": member.user_id},
        )
        if cut and detail == "daily":
            await emit(
                s,
                "account.member.changed",
                {"home_id": member.home_id, "user_id": member.user_id, "detail": detail},
            )


async def set_daily(client, owner, member):
    await set_detail(member, "daily")


async def remove(home_id, user_id):
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("DELETE FROM public.tb_home_member WHERE home_id = :h AND user_id = :u"),
            {"h": home_id, "u": user_id},
        )
        await emit(s, "account.member.removed", {"home_id": home_id, "user_id": user_id})


async def seed_own_things(member):
    async with SessionLocal() as s, s.begin():
        p = {"h": member.home_id, "u": member.user_id}
        await s.execute(
            text("INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u)"), p
        )
        await s.execute(
            text(
                "INSERT INTO public.tb_savings_plan (user_id, home_id, start_on, end_on, "
                "model_version, forecast_kwh, actions) VALUES (:u, :h, current_date, "
                "current_date, 'v', 1, '[]'::jsonb)"
            ),
            p,
        )


async def own_things(home_id, user_id) -> int:
    async with SessionLocal() as s:
        return await s.scalar(
            text(
                "SELECT (SELECT count(*) FROM ai.ai_conversation WHERE home_id = :h AND "
                "user_id = :u) + (SELECT count(*) FROM public.tb_savings_plan WHERE "
                "home_id = :h AND user_id = :u)"
            ),
            {"h": home_id, "u": user_id},
        )


async def test_removing_or_leaving_takes_the_persons_things_with_it(
    client, make_member, deliver_events
):
    owner = await make_member("owner")
    removed = await make_member("member", home_id=owner.home_id)
    leaving = await make_member("member", home_id=owner.home_id)
    for m in (removed, leaving):
        await seed_own_things(m)
        assert await own_things(owner.home_id, m.user_id) == 2

    await remove(owner.home_id, removed.user_id)
    await remove(owner.home_id, leaving.user_id)
    assert await deliver_events() >= 2  # one event each: the consumers do the rest

    for m in (removed, leaving):
        assert await own_things(owner.home_id, m.user_id) == 0


async def chats(home_id, user_id) -> int:
    async with SessionLocal() as s:
        return await s.scalar(
            text("SELECT count(*) FROM ai.ai_conversation WHERE home_id = :h AND user_id = :u"),
            {"h": home_id, "u": user_id},
        )


async def test_cutting_a_member_to_daily_deletes_their_chats_here(
    client, make_member, deliver_events
):
    owner = await make_member("owner")
    member = await make_member("member", home_id=owner.home_id)
    await set_detail(member, "full")
    await seed_own_things(member)

    await set_daily(client, owner, member)  # old answers may name hours
    await deliver_events()

    assert await chats(owner.home_id, member.user_id) == 0
    assert await own_things(owner.home_id, member.user_id) == 1  # the savings plan stays
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u)"),
            {"h": owner.home_id, "u": member.user_id},
        )
    await set_daily(client, owner, member)  # already daily: no event, chats made by day stay
    await deliver_events()
    assert await chats(owner.home_id, member.user_id) == 1


async def test_a_daily_member_gets_no_figure_finer_than_a_day(client, make_member):
    owner = await make_member("owner")
    member = await make_member("member", home_id=owner.home_id)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_alert (home_id, kind, severity, ts, dedup_key, payload) "
                "VALUES (:h, 'device_anomaly', 'warning', '2026-11-20 02:13+07', 'x', "
                "CAST(:p AS jsonb))"
            ),
            {
                "h": owner.home_id,
                "p": json.dumps({"signal": "odd_hour", "value": 2.0, "at": "02:13"}),
            },
        )
    await set_daily(client, owner, member)

    for path in ("/api/v1/energy/activity", "/api/v1/expected"):
        params = {"from": PERIOD["since"], "to": PERIOD["until"]} if path.endswith("ed") else None
        r = await client.get(path, params=params, headers=member.headers)
        assert (r.status_code, r.json()["code"]) == (403, "detail_restricted"), path
    r = await client.get("/api/v1/energy/stream", headers=member.headers)
    assert r.status_code == 403
    assert (await client.get("/api/v1/energy/overview", headers=member.headers)).json()[
        "live"
    ] is None
    (alert,) = (await client.get("/api/v1/insights/alerts", headers=member.headers)).json()
    assert alert["ts"].startswith(("2026-11-19T17:00", "2026-11-20T00:00"))
    assert alert["payload"] == {"signal": "odd_hour"}
    (full,) = (await client.get("/api/v1/insights/alerts", headers=owner.headers)).json()
    assert full["payload"]["value"] == 2.0
    home = (await client.get("/api/v1/homes/current", headers=member.headers)).json()
    assert (home["detail"], home["ai_detail_effective"]) == ("daily", "daily")


async def test_a_daily_member_sets_no_watch_on_the_moment(client, make_member, deliver_events):
    owner = await make_member("owner", ai_detail="hourly")
    member = await make_member("member", home_id=owner.home_id)
    body = {"metric": "power_w", "op": "gt", "threshold": 99999, "label": "x"}
    made = await client.post("/api/v1/insights/watches", json=body, headers=member.headers)
    assert made.status_code == 201, made.text
    await set_daily(client, owner, member)
    await deliver_events()
    left = (await client.get("/api/v1/insights/watches", headers=member.headers)).json()
    assert [w for w in left if w["status"] == "active"] == []  # the old one stops
    r = await client.post("/api/v1/insights/watches", json=body, headers=member.headers)
    assert r.status_code >= 400 and r.json()["code"] == "needs_hourly", r.text


async def test_wappi_answers_a_daily_member_by_day(client, make_member):
    from app.modules.home.api import Home, Member, ai_detail

    owner = await make_member("owner", ai_detail="hourly")
    member = await make_member("member", home_id=owner.home_id)
    async with SessionLocal() as s:
        home = await s.get(Home, owner.home_id)
    mine = Member(owner.home_id, member.user_id, "member", "full")
    assert ai_detail(home, mine) == "hourly"
    assert ai_detail(home, Member(owner.home_id, member.user_id, "member", "daily")) == "daily"


@pytest.mark.skipif(not settings.copilot_database_url, reason="COPILOT_DATABASE_URL is not set")
async def test_a_daily_members_own_query_sees_no_clock_time(client, make_member):
    owner = await make_member("owner", ai_detail="hourly")
    member = await make_member("member", home_id=owner.home_id)
    await set_daily(client, owner, member)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_alert (home_id, kind, severity, ts, dedup_key) "
                "VALUES (:h, 'standby_high', 'info', '2026-11-20 13:13+07', 'q')"
            ),
            {"h": owner.home_id},
        )
    sql = (
        "SELECT extract(hour FROM ts AT TIME ZONE 'Asia/Ho_Chi_Minh') "
        "FROM copilot_ro.alert ORDER BY ts DESC LIMIT 1"
    )
    body = {"metric": "sql", "sql": sql, "op": "gt", "threshold": 99, "label": "x"}
    r = await client.post("/api/v1/insights/watches", json=body, headers=member.headers)
    if r.status_code != 201:  # the route may not take a custom query: ask the service
        from app.modules.insight.services import create_watch

        async with SessionLocal() as s, s.begin():
            _, value = await create_watch(
                s, member.user_id, owner.home_id, now=datetime.now(UTC), **body
            )
    else:
        value = r.json()["value_now"]
    assert float(value) == 0


async def test_a_daily_member_sees_devices_without_what_they_do_now(client, make_member):
    owner = await make_member("owner")
    member = await make_member("member", home_id=owner.home_id)
    async with SessionLocal() as s, s.begin():
        device = await s.scalar(
            text(
                "INSERT INTO public.tb_device (home_id, device_type_code, name, origin) "
                "VALUES (:h, 'kettle', 'K', 'nilm') RETURNING id"
            ),
            {"h": owner.home_id},
        )
        series = await s.scalar(
            text(
                "INSERT INTO public.tb_series (home_id, kind, device_id, metric, unit) "
                "VALUES (:h, 'device', :d, 'power_w', 'W') RETURNING series_id"
            ),
            {"h": owner.home_id, "d": device},
        )
        await s.execute(
            text(
                "INSERT INTO public.tb_device_estimate (series_id, ts, value) "
                "VALUES (:s, now() - interval '1 minute', 500)"
            ),
            {"s": series},
        )
    await set_daily(client, owner, member)

    (listed,) = (await client.get("/api/v1/energy/devices", headers=member.headers)).json()
    one = (await client.get(f"/api/v1/energy/devices/{device}", headers=member.headers)).json()

    assert (listed["on"], listed["watts"], one["on"], one["watts"]) == (None,) * 4
    assert (one["power"], one["cycles"]) == ([], [])


async def test_an_open_stream_ends_when_the_member_is_cut_to_daily(
    client, make_member, monkeypatch
):
    from app.common import membership
    from app.modules.energy.routes import dashboard

    owner = await make_member("owner")
    member = await make_member("member", home_id=owner.home_id)
    polls = []

    async def readings(_session, _home, _last):
        polls.append(1)
        if len(polls) == 2:  # the first call after the stream's opening one
            await set_daily(client, owner, member)
            membership.reset()  # the 30 s cache has run out
        return []

    monkeypatch.setattr(dashboard.services, "main_readings", readings)
    monkeypatch.setattr(dashboard, "STREAM_POLL_S", 0)
    monkeypatch.setattr(dashboard, "STREAM_MAX", timedelta(seconds=3))

    await client.get("/api/v1/energy/stream", headers=member.headers)

    assert len(polls) == 2
