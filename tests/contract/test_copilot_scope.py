"""Copilot's query_data (token from energy over HTTP) and energy's custom-watch question both
get a scope token with the level: they cross the two services, so the test lives here."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import text

from app.database import SessionLocal
from app.main import app
from app.modules.tools.services import tools
from copilot_service.services import tool_client
from copilot_service.services import tools as copilot_tools


@pytest.fixture(autouse=True)
def energy_is_core(monkeypatch):
    """Copilot's calls to energy reach core's app in process."""
    from httpx import ASGITransport

    monkeypatch.setattr(copilot_tools.settings, "internal_service_key", "svc-key")
    monkeypatch.setattr(tool_client, "_transport", ASGITransport(app=app))
    tool_client.reset()
    yield
    tool_client.reset()


@pytest.mark.parametrize("detail", ["daily", "hourly"])
async def test_text2sql_tokens_carry_the_level(make_member, monkeypatch, detail):
    import httpx

    me = await make_member("owner")
    tokens = []

    def refuse(request):
        import json

        tokens.append(json.loads(request.content)["scope_token"])
        return httpx.Response(401)

    real = httpx.AsyncClient
    monkeypatch.setattr(
        copilot_tools.httpx,
        "AsyncClient",
        lambda **kw: real(**({"transport": httpx.MockTransport(refuse)} | kw)),
    )
    monkeypatch.setattr(copilot_tools.settings, "text2sql_connection_id", "x")
    monkeypatch.setattr(tools.settings, "text2sql_connection_id", "x")
    async with SessionLocal() as s:
        ctx = tools.Ctx(s, me.home_id, datetime.now(UTC), "vi", detail=detail)
        await copilot_tools.query_data(
            copilot_tools.Ctx(s, me.home_id, ctx.now, "vi", detail=detail), "Giờ nào?"
        )
        await tools._one_number_sql(ctx, "kWh hôm nay?")
        got = await s.scalars(
            text("SELECT detail FROM public.tb_scope_token WHERE token = ANY(CAST(:t AS uuid[]))"),
            {"t": tokens},
        )
        assert list(got) == [detail, detail]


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
