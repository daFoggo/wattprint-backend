"""Copilot's query_data and energy's custom-watch question both send text2sql a signed claim with
the level: they cross the two services, so the test lives here."""

from datetime import UTC, datetime

import pytest
from wattprint_common import claims

from app.database import SessionLocal
from app.modules.tools.services import tools
from copilot_service.services import tools as copilot_tools


@pytest.mark.parametrize("detail", ["daily", "hourly"])
async def test_text2sql_claims_carry_the_home_and_level(make_member, monkeypatch, detail):
    import httpx

    me = await make_member("owner")
    tokens = []

    def refuse(request):
        import json

        tokens.append(json.loads(request.content)["claim"])
        return httpx.Response(401)

    real = httpx.AsyncClient
    monkeypatch.setattr(
        copilot_tools.httpx,
        "AsyncClient",
        lambda **kw: real(**({"transport": httpx.MockTransport(refuse)} | kw)),
    )
    monkeypatch.setattr(copilot_tools.settings, "text2sql_connection_id", "x")
    monkeypatch.setattr(tools.settings, "text2sql_connection_id", "x")
    monkeypatch.setattr(copilot_tools.settings, "text2sql_service_key", "k" * 40)
    monkeypatch.setattr(tools.settings, "text2sql_service_key", "k" * 40)
    async with SessionLocal() as s:
        ctx = tools.Ctx(s, me.home_id, datetime.now(UTC), "vi", detail=detail)
        await copilot_tools.query_data(
            copilot_tools.Ctx(s, me.home_id, ctx.now, "vi", detail=detail), "Giờ nào?"
        )
        await tools._one_number_sql(ctx, "kWh hôm nay?")
    got = [claims.verify(t, "k" * 40) for t in tokens]
    assert [(c["home_id"], c["detail"]) for c in got] == [(str(me.home_id), detail)] * 2


async def test_both_sides_send_text2sql_the_service_key(make_member, monkeypatch):
    import httpx

    me = await make_member("owner")
    keys = []

    def refuse(request):
        keys.append((request.url.path, request.headers.get("X-Service-Key")))
        return httpx.Response(401, json={"detail": "no key"})

    real = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: real(**({"transport": httpx.MockTransport(refuse)} | kw)),
    )
    monkeypatch.setattr(copilot_tools.settings, "text2sql_connection_id", "x")
    monkeypatch.setattr(tools.settings, "text2sql_connection_id", "x")
    monkeypatch.setattr(copilot_tools.settings, "text2sql_service_key", "k" * 40)
    monkeypatch.setattr(tools.settings, "text2sql_service_key", "k" * 40)
    async with SessionLocal() as s:
        now = datetime.now(UTC)
        await copilot_tools.query_data(copilot_tools.Ctx(s, me.home_id, now, "vi"), "Giờ nào?")
        sql, why = await tools._one_number_sql(tools.Ctx(s, me.home_id, now, "vi"), "kWh?")
    assert keys == [(copilot_tools.T2S_STREAM, "k" * 40), (tools.T2S_CHAT, "k" * 40)]
    assert (sql, why) == (None, "text2sql answered 401")
