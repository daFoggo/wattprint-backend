from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import text

from app.config import settings
from app.database import SessionLocal


@pytest.fixture(autouse=True)
def enforced(monkeypatch):
    monkeypatch.setattr(settings, "consent_enforced", True)


async def rows(user_id, purpose):
    async with SessionLocal() as s:
        return (
            (
                await s.execute(
                    text(
                        "SELECT granted FROM public.tb_consent WHERE user_id = :u AND purpose = :p "
                        "ORDER BY created_at, id"
                    ),
                    {"u": user_id, "p": purpose},
                )
            )
            .scalars()
            .all()
        )


async def test_every_purpose_starts_off_and_each_change_adds_one_row(client, make_member):
    me = await make_member("owner", consent=())
    r = await client.get("/api/v1/users/me/consents", headers=me.headers)
    assert {c["purpose"]: c["granted"] for c in r.json()} == {
        "wappi": False,
        "voice": False,
        "email": False,
    }
    for granted in (True, False, True):
        r = await client.put(
            "/api/v1/users/me/consents/wappi", json={"granted": granted}, headers=me.headers
        )
        assert r.status_code == 200 and r.json()["granted"] is granted
    assert await rows(me.user_id, "wappi") == [True, False, True]
    bad = await client.put(
        "/api/v1/users/me/consents/ads", json={"granted": True}, headers=me.headers
    )
    assert bad.status_code == 422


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
    url = "/api/v1/users/me/consents/wappi"
    assert (await client.put(url, json={"granted": False}, headers=me.headers)).status_code == 200
    r = await client.post("/api/v1/copilot/chat", json={"question": "Xin chào"}, headers=me.headers)
    assert r.status_code == 403


async def test_the_outbound_log_lists_my_last_30_days(client, make_member):
    from wattprint_common import outbound

    me = await make_member("owner")
    other = await make_member("owner")
    await outbound.record("openrouter", "wappi", ["question"], "daily", user_id=me.user_id)
    await outbound.record("openweather", "weather", ["province location"])  # names nobody
    await outbound.record("openrouter", "wappi", ["question"], user_id=other.user_id)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_outbound_log (created_at, user_id, party, purpose, data) "
                "VALUES (now() - interval '31 days', :u, 'astralx', 'voice', '{x}')"
            ),
            {"u": me.user_id},
        )
    r = await client.get("/api/v1/users/me/outbound", headers=me.headers)
    assert r.status_code == 200
    got = [(x["party"], x["purpose"], x["data"], x["detail"]) for x in r.json()]
    assert got == [("openrouter", "wappi", ["question"], "daily")]


@pytest.fixture
def notification(monkeypatch):
    """The notification service's /internal/outbound as a MockTransport, swappable per test."""
    from app.modules.auth.services import clients

    class Fake:
        rows: list[dict] = []
        down = False
        seen: list[httpx.Request] = []

    def handle(request):
        Fake.seen.append(request)
        if Fake.down:
            raise httpx.ConnectError("down")
        return httpx.Response(200, json=Fake.rows)

    Fake.rows, Fake.down, Fake.seen = [], False, []
    monkeypatch.setattr(clients, "_transport", httpx.MockTransport(handle))
    monkeypatch.setattr(clients, "_made", {})
    monkeypatch.setattr(settings, "internal_service_key", "svc-key")
    return Fake


async def test_outbound_merges_the_notification_rows_newest_first(
    client, make_member, notification
):
    from wattprint_common import outbound

    me = await make_member("owner")
    await outbound.record("openrouter", "wappi", ["question"], "daily", user_id=me.user_id)
    now = datetime.now(UTC)
    notification.rows = [
        {"created_at": (now + timedelta(minutes=1)).isoformat(), "party": "smtp",
         "purpose": "email", "data": ["email address", "alert"], "detail": None},
        {"created_at": (now - timedelta(days=1)).isoformat(), "party": "telegram",
         "purpose": "ops", "data": ["nilm_lag"], "detail": None},
    ]  # fmt: skip
    r = await client.get("/api/v1/users/me/outbound", headers=me.headers)
    assert r.status_code == 200 and "x-missing-services" not in r.headers
    assert [x["party"] for x in r.json()] == ["smtp", "openrouter", "telegram"]
    (req,) = notification.seen
    assert req.headers["x-service-key"] == "svc-key"
    assert req.url.params["user_id"] == str(me.user_id)
    assert req.url.path.endswith("/internal/outbound")


async def test_outbound_without_the_notification_service_is_ours_and_says_so(
    client, make_member, notification
):
    from wattprint_common import outbound

    me = await make_member("owner")
    await outbound.record("openrouter", "wappi", ["question"], "daily", user_id=me.user_id)
    notification.down = True
    r = await client.get("/api/v1/users/me/outbound", headers=me.headers)
    assert r.status_code == 200
    assert [x["party"] for x in r.json()] == ["openrouter"]
    assert r.headers["x-missing-services"] == "notification"
