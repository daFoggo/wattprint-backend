"""POST /internal/tools/{name} (M4.1a): the 15 energy tools over HTTP, service key only."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import text

from app.database import SessionLocal
from app.modules.tools.api import TOOLS, Ctx, run_tool

SVC = {"x-service-key": "svc-key"}
URL = "/api/v1/internal/tools/{}"
READS = {
    "devices_breakdown": {"days": 7},
    "current_bill": {},
    "bill_forecast": {},
    "bill_history": {},
    "device_forecast": {},
    "explain_usage": {"period": "week"},
    "compare_periods": {},
    "weather": {},
    "cohort": {},
    "alerts": {},
    "standby": {},
    "propose_plan": {"actions": ["nope.x"]},
    "list_watches": {},
}
WATCH = {"metric": "power_w", "op": "gt", "threshold": 1, "label": "x"}


def body(me, name, args, **extra):
    return {"home_id": str(me.home_id), "user_id": str(me.user_id), "args": args, **extra}


def test_the_endpoint_covers_the_15_energy_tools():
    assert set(READS) | {"create_watch", "cancel_watch"} == set(TOOLS) - {
        "query_data",
        "search_documents",
    }


@pytest.mark.parametrize("name", READS)
async def test_a_read_tool_answers_as_run_tool_does(client, make_member, name):
    me = await make_member("owner")
    r = await client.post(URL.format(name), headers=SVC, json=body(me, name, READS[name]))
    assert r.status_code == 200, r.text
    got = r.json()
    async with SessionLocal() as s:
        ctx = Ctx(s, me.home_id, datetime.now(UTC), "vi", user_id=me.user_id)
        out, ok, _ = await run_tool(ctx, name, READS[name])
    want = {
        "ok": ok,
        "data": out.data,
        "detail": out.detail,
        "tier": out.tier,
        "sources": out.sources,
        "widgets": [w.model_dump(mode="json") for w in out.widgets],
        "links": out.links,
        "sql": out.sql,
    }
    assert {k: got[k] for k in want} == want
    assert isinstance(got["ms"], int)


async def test_a_write_runs_once_per_key(client, make_member):
    me = await make_member("owner")
    h = SVC | {"idempotency-key": f"{uuid.uuid4()}:1:0"}
    first = await client.post(URL.format("create_watch"), headers=h, json=body(me, "", WATCH))
    again = await client.post(URL.format("create_watch"), headers=h, json=body(me, "", WATCH))
    assert first.status_code == again.status_code == 200
    assert first.json()["ok"] and again.json() == first.json()
    async with SessionLocal() as s:
        n = await s.scalar(
            text("SELECT count(*) FROM public.tb_watch WHERE home_id = :h"), {"h": me.home_id}
        )
    assert n == 1


async def test_a_write_without_a_key_is_422(client, make_member):
    me = await make_member("owner")
    for name in ("create_watch", "cancel_watch"):
        r = await client.post(URL.format(name), headers=SVC, json=body(me, name, {}))
        assert r.status_code == 422


async def test_a_viewer_cannot_write(client, make_member):
    me = await make_member("viewer")
    h = SVC | {"idempotency-key": f"{uuid.uuid4()}:1:0"}
    r = await client.post(
        URL.format("create_watch"), headers=h, json=body(me, "", WATCH, read_only=True)
    )
    assert r.status_code == 200
    assert not r.json()["ok"] and "read-only" in r.json()["data"]["error"]


async def test_a_bad_call_is_ok_false_and_an_unknown_tool_404(client, make_member):
    me = await make_member("owner")
    bad = await client.post(URL.format("weather"), headers=SVC, json=body(me, "", {"nope": 1}))
    assert bad.status_code == 200 and not bad.json()["ok"]
    assert "invalid call" in bad.json()["data"]["error"]
    for name in ("nope", "query_data"):
        r = await client.post(URL.format(name), headers=SVC, json=body(me, "", {}))
        assert r.status_code == 404


async def test_the_service_key_is_required(client, make_member):
    me = await make_member("owner")
    for headers in ({}, {"x-service-key": "wrong"}):
        r = await client.post(URL.format("weather"), headers=headers, json=body(me, "", {}))
        assert r.status_code in (401, 403)


async def _watches(home_id) -> int:
    async with SessionLocal() as s:
        return await s.scalar(
            text("SELECT count(*) FROM public.tb_watch WHERE home_id = :h"), {"h": home_id}
        )


async def _records() -> int:
    async with SessionLocal() as s:
        return await s.scalar(text("SELECT count(*) FROM public.tb_idempotency"))


async def test_a_dry_run_previews_and_saves_nothing(client, make_member):
    me = await make_member("owner")
    before = await _records()
    r = await client.post(
        URL.format("create_watch"), headers=SVC, json=body(me, "", WATCH, dry_run=True)
    )
    assert r.status_code == 200 and r.json()["ok"], r.text
    assert r.json()["data"]["would_save"] and "saved" not in r.json()["data"]
    assert await _watches(me.home_id) == 0
    assert await _records() == before  # no key needed, none stored


async def test_a_dry_run_cancel_names_the_watch_and_keeps_it(client, make_member):
    me = await make_member("owner")
    h = SVC | {"idempotency-key": f"{uuid.uuid4()}:1:0"}
    made = await client.post(URL.format("create_watch"), headers=h, json=body(me, "", WATCH))
    wid = made.json()["data"]["watch_id"]
    r = await client.post(
        URL.format("cancel_watch"),
        headers=SVC,
        json=body(me, "", {"watch_id": wid}, dry_run=True),
    )
    assert r.json()["ok"] and r.json()["data"]["would_cancel"]
    async with SessionLocal() as s:
        st = await s.scalar(text("SELECT status FROM public.tb_watch WHERE id = :i"), {"i": wid})
    assert st == "active"


async def test_the_same_watch_twice_is_duplicate_watch(client, make_member):
    me = await make_member("owner")
    key = lambda: SVC | {"idempotency-key": f"{uuid.uuid4()}:1:0"}  # noqa: E731
    first = await client.post(URL.format("create_watch"), headers=key(), json=body(me, "", WATCH))
    assert first.json()["ok"]
    for extra in ({}, {"dry_run": True}):
        again = await client.post(
            URL.format("create_watch"), headers=key(), json=body(me, "", WATCH, **extra)
        )
        assert not again.json()["ok"] and again.json()["data"]["error"] == "duplicate_watch"
    other = await client.post(
        URL.format("create_watch"),
        headers=key(),
        json=body(me, "", WATCH | {"threshold": 2}),
    )
    assert other.json()["ok"]
    assert await _watches(me.home_id) == 2


async def test_a_custom_watch_uses_the_service_sql_and_the_model_cannot_set_it(
    client, make_member, monkeypatch
):
    from app.modules.tools.services import tools

    me = await make_member("owner")
    seen = {}

    async def fake(s, *a, **kw):
        seen.update(kw)
        raise tools.WatchError("custom_sql_disabled", "stub")

    async def never(ctx, question):
        raise AssertionError("text2sql must not run twice")

    monkeypatch.setattr(tools, "create_watch", fake)
    monkeypatch.setattr(tools, "_one_number_sql", never)
    args = {"metric": "custom", "op": "gt", "threshold": 1, "label": "x", "question": "q"}
    r = await client.post(
        URL.format("create_watch"),
        headers=SVC,
        json=body(me, "", args, dry_run=True, sql="SELECT 1"),
    )
    assert r.json()["data"]["error"] == "custom_sql_disabled" and seen["sql"] == "SELECT 1"
    inject = await client.post(
        URL.format("create_watch"),
        headers=SVC,
        json=body(me, "", args | {"sql": "SELECT 1"}, dry_run=True),
    )
    assert not inject.json()["ok"] and "invalid call" in inject.json()["data"]["error"]


async def test_watch_views_name_the_device_from_the_home(client, make_member):
    # Wappi's confirm card shows the device as stored, never the model's words for it
    me = await make_member("owner")
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_device (home_id, device_type_code, name, origin) "
                "VALUES (:h, 'fridge', 'Tủ lạnh Toshiba', 'manual')"
            ),
            {"h": me.home_id},
        )
    args = {"metric": "device_on", "op": "gt", "threshold": 0, "label": "Tủ", "device": "tủ lạnh"}
    dry = await client.post(
        URL.format("create_watch"), headers=SVC, json=body(me, "", args, dry_run=True)
    )
    assert dry.json()["data"]["device"] == "Tủ lạnh Toshiba"
    h = SVC | {"idempotency-key": f"{uuid.uuid4()}:1:0"}
    wid = await client.post(URL.format("create_watch"), headers=h, json=body(me, "", args))
    wid = wid.json()["data"]["watch_id"]
    cancel = await client.post(
        URL.format("cancel_watch"), headers=SVC, json=body(me, "", {"watch_id": wid}, dry_run=True)
    )
    assert cancel.json()["data"]["device"] == "Tủ lạnh Toshiba"
    listed = await client.post(URL.format("list_watches"), headers=SVC, json=body(me, "", {}))
    assert [w["device"] for w in listed.json()["data"]["watches"]] == ["Tủ lạnh Toshiba"]
