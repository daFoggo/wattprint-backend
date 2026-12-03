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


async def test_scope_token_names_the_home_and_level_for_5_minutes(client, make_member):
    me = await make_member("owner")
    r = await client.post(
        URL.format("query_data/scope"),
        headers=SVC,
        json={"home_id": str(me.home_id), "detail": "hourly"},
    )
    assert r.status_code == 200, r.text
    token = r.json()["token"]
    async with SessionLocal() as s:
        row = (
            await s.execute(
                text(
                    "SELECT home_id, detail, expires_at - now() AS left "
                    "FROM public.tb_scope_token WHERE token = :t"
                ),
                {"t": token},
            )
        ).one()
    assert (row.home_id, row.detail) == (me.home_id, "hourly")
    assert 240 < row.left.total_seconds() <= 300
    for headers, payload in [({}, {"home_id": str(me.home_id)}), (SVC, {"home_id": "nope"})]:
        bad = await client.post(URL.format("query_data/scope"), headers=headers, json=payload)
        assert bad.status_code in (401, 403, 422)
