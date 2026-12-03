from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import text

from account_service.database import SessionLocal
from account_service.settings import settings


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


async def test_withdrawing_is_a_new_row_that_reads_as_off(client, make_member):
    me = await make_member("owner")  # agreed to wappi and voice
    url = "/api/v1/users/me/consents/wappi"
    assert (await client.put(url, json={"granted": False}, headers=me.headers)).status_code == 200
    got = {
        c["purpose"]: c["granted"]
        for c in (await client.get(url.rsplit("/", 1)[0], headers=me.headers)).json()
    }
    assert got == {"wappi": False, "voice": True, "email": False}


def _row(party, purpose="wappi", minutes=0, detail=None):
    at = datetime.now(UTC) + timedelta(minutes=minutes)
    return {"created_at": at.isoformat(), "party": party, "purpose": purpose,
            "data": ["question"], "detail": detail}  # fmt: skip


@pytest.fixture
def senders(monkeypatch):
    """The /internal/outbound of the three services that send: rows and outage per service."""
    from account_service.services import clients

    class Fake:
        rows: dict[str, list[dict]] = {}
        down: set[str] = set()
        seen: dict[str, httpx.Request] = {}

    def transport(name):
        def handle(request):
            Fake.seen[name] = request
            if name in Fake.down:
                raise httpx.ConnectError("down")
            return httpx.Response(200, json=Fake.rows.get(name, []))

        return httpx.MockTransport(handle)

    Fake.rows, Fake.down, Fake.seen = {}, set(), {}
    for name, attr in (
        ("notification", "_transport"),
        ("energy", "_energy_transport"),
        ("copilot", "_copilot_transport"),
    ):
        monkeypatch.setattr(clients, attr, transport(name))
    monkeypatch.setattr(clients, "_made", {})
    monkeypatch.setattr(settings, "internal_service_key", "svc-key")
    return Fake


async def test_outbound_merges_the_three_senders_newest_first(client, make_member, senders):
    me = await make_member("owner")
    chat = _row("openrouter", detail="daily")
    senders.rows = {
        "notification": [_row("smtp", "email", minutes=1)],
        # one table until the databases split: both services answer with the same row
        "energy": [chat, _row("telegram", "ops", minutes=-60)],
        "copilot": [chat],
    }
    r = await client.get("/api/v1/users/me/outbound", headers=me.headers)
    assert r.status_code == 200 and "x-missing-services" not in r.headers
    assert [x["party"] for x in r.json()] == ["smtp", "openrouter", "telegram"]
    paths = {name: q.url.path for name, q in senders.seen.items()}
    assert paths["energy"].endswith("/internal/energy/outbound")
    assert paths["copilot"].endswith("/api/v1/internal/outbound")
    assert paths["notification"].endswith("/api/v1/internal/outbound")
    for q in senders.seen.values():
        assert q.headers["x-service-key"] == "svc-key"
        assert q.url.params["user_id"] == str(me.user_id)


async def test_outbound_names_each_sender_that_cannot_answer(client, make_member, senders):
    me = await make_member("owner")
    senders.rows = {"copilot": [_row("openrouter")]}
    senders.down = {"energy", "notification"}
    r = await client.get("/api/v1/users/me/outbound", headers=me.headers)
    assert r.status_code == 200
    assert [x["party"] for x in r.json()] == ["openrouter"]
    assert r.headers["x-missing-services"] == "energy,notification"
