"""Who may call what: the gateway's headers decide (consent, role, home), the row decides owner."""

import httpx
import pytest
from sqlalchemy import text

from copilot_service.database import SessionLocal
from copilot_service.services import llm

CHAT = "/api/v1/copilot/chat"
BASE = "/api/v1/copilot/conversations"


async def test_a_request_without_the_gateway_is_401(client):
    r = await client.get(BASE, headers={})
    assert (r.status_code, r.json()["code"]) == (401, "invalid_credentials")


async def test_an_account_without_a_home_is_404(client, make_member):
    me = await make_member("owner")
    headers = {**me.headers, "x-home-id": "none"}
    r = await client.get(BASE, headers=headers)
    assert (r.status_code, r.json()["code"]) == (404, "home_not_found")


async def test_without_consent_nothing_leaves(client, make_member, monkeypatch):
    me = await make_member("owner", consent=())
    calls = []
    real = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(lambda r: calls.append(r)), **kw),
    )
    monkeypatch.setattr(llm, "stream", lambda *a: (_ for _ in ()).throw(AssertionError("sent")))
    r = await client.post(CHAT, json={"question": "Xin chào"}, headers=me.headers)
    assert (r.status_code, r.json()["code"], r.json()["purpose"]) == (
        403,
        "consent_required",
        "wappi",
    )
    webm = {**me.headers, "Content-Type": "audio/webm"}
    r = await client.post("/api/v1/copilot/voice/transcribe", content=b"x", headers=webm)
    assert (r.status_code, r.json()["purpose"]) == (403, "voice")
    assert calls == []


@pytest.mark.parametrize("role", ["owner", "member", "viewer"])
async def test_every_role_reads_and_deletes_its_own_conversations(client, make_member, role):
    me = await make_member(role)
    async with SessionLocal() as s, s.begin():
        conv = await s.scalar(
            text("INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u) RETURNING id"),
            {"h": me.home_id, "u": me.user_id},
        )
    assert (await client.get(f"{BASE}/{conv}", headers=me.headers)).status_code == 200
    assert (await client.delete(f"{BASE}/{conv}", headers=me.headers)).status_code == 204
    assert (await client.get(f"{BASE}/{conv}", headers=me.headers)).status_code == 404


async def test_another_homes_owner_sees_none_of_it(client, make_member):
    me, other = await make_member("owner"), await make_member("owner")
    async with SessionLocal() as s, s.begin():
        conv = await s.scalar(
            text("INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u) RETURNING id"),
            {"h": me.home_id, "u": me.user_id},
        )
    for call in (client.get, client.delete):
        assert (await call(f"{BASE}/{conv}", headers=other.headers)).status_code == 404
    assert (await client.get(BASE, headers=other.headers)).json() == []


@pytest.mark.parametrize(
    ("header", "want"),
    [(None, "daily"), ("daily", "daily"), ("hourly", "hourly"), ("full", "daily"), ("x", "daily")],
)
def test_the_level_comes_from_the_gateway_and_fails_closed(header, want):
    from copilot_service.dependencies import ai_detail

    assert ai_detail(header) == want
