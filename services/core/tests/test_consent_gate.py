import httpx
import pytest
from sqlalchemy import text
from wattprint_common.outbound import CONSENT_VERSION

from app.config import settings
from app.database import SessionLocal


@pytest.fixture(autouse=True)
def enforced(monkeypatch):
    monkeypatch.setattr(settings, "consent_enforced", True)


async def test_without_consent_nothing_leaves(client, make_member, monkeypatch):
    from app.modules.copilot.services import llm

    me = await make_member("owner", consent=())
    calls = []
    real = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(lambda r: calls.append(r)), **kw),
    )
    monkeypatch.setattr(llm, "stream", lambda *a: (_ for _ in ()).throw(AssertionError("sent")))
    r = await client.post("/api/v1/copilot/chat", json={"question": "Xin chào"}, headers=me.headers)
    assert (r.status_code, r.json()["code"], r.json()["purpose"]) == (
        403,
        "consent_required",
        "wappi",
    )
    webm = {**me.headers, "Content-Type": "audio/webm"}
    r = await client.post("/api/v1/copilot/voice/transcribe", content=b"x", headers=webm)
    assert (r.status_code, r.json()["purpose"]) == (403, "voice")
    assert calls == []


async def test_withdrawing_blocks_at_once(client, make_member):
    me = await make_member("owner")  # agreed to wappi and voice
    async with SessionLocal() as s, s.begin():  # what the account service's PUT consent writes
        await s.execute(
            text(
                "INSERT INTO public.tb_consent (user_id, purpose, granted, version) "
                "VALUES (:u, 'wappi', false, :v)"
            ),
            {"u": me.user_id, "v": CONSENT_VERSION},
        )
    r = await client.post("/api/v1/copilot/chat", json={"question": "Xin chào"}, headers=me.headers)
    assert r.status_code == 403
