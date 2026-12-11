import pytest
from sqlalchemy import select
from wattprint_common.demo import GUEST_DOMAIN

from account_service.database import SessionLocal
from account_service.models import AccountAudit
from account_service.services import account_settings
from account_service.settings import settings


@pytest.fixture(autouse=True)
def clear_windows(monkeypatch):
    account_settings._reset_windows.clear()
    monkeypatch.setattr(settings, "wattprint_web_client_secret", "web-secret")
    yield
    account_settings._reset_windows.clear()


async def test_unknown_and_known_email_answer_alike(client, monkeypatch, kc_admin):
    recorded: list[tuple[str, str]] = []

    async def fake_send_reset(email: str, ip: str) -> None:
        recorded.append((email, ip))

    monkeypatch.setattr(account_settings, "send_reset", fake_send_reset)

    r_known = await client.post("/api/v1/users/password-reset", json={"email": "known@example.com"})
    r_unknown = await client.post(
        "/api/v1/users/password-reset", json={"email": "nobody@example.com"}
    )
    assert r_known.status_code == 202
    assert r_unknown.status_code == 202
    assert r_known.content == b""
    assert r_unknown.content == b""
    assert [e for e, _ in recorded] == ["known@example.com", "nobody@example.com"]
    assert kc_admin.calls == []


async def test_known_email_gets_update_password_mail(kc_admin):
    kc_admin.users["sub-known"] = {
        "id": "sub-known",
        "email": "alice@example.com",
        "username": "alice@example.com",
    }
    await account_settings.send_reset("alice@example.com", "10.0.0.1")
    assert kc_admin.actions_emailed == [("sub-known", ["UPDATE_PASSWORD"])]
    async with SessionLocal() as s:
        row = await s.scalar(
            select(AccountAudit)
            .where(AccountAudit.action == "password_reset_requested")
            .order_by(AccountAudit.created_at.desc())
        )
        assert row is not None
        assert row.ip == "10.0.0.1"


async def test_unknown_email_sends_nothing(kc_admin):
    await account_settings.send_reset("ghost@example.com", "10.0.0.2")
    assert kc_admin.actions_emailed == []


async def test_guest_email_gets_no_mail(kc_admin):
    guest = f"guest-abc123@{GUEST_DOMAIN}"
    kc_admin.users["sub-guest"] = {"id": "sub-guest", "email": guest, "username": guest}
    await account_settings.send_reset(guest, "10.0.0.3")
    assert kc_admin.actions_emailed == []


async def test_fourth_request_for_one_email_is_429(client, monkeypatch):
    async def noop(email: str, ip: str) -> None:
        return None

    monkeypatch.setattr(account_settings, "send_reset", noop)
    for _ in range(3):
        r = await client.post("/api/v1/users/password-reset", json={"email": "limit@example.com"})
        assert r.status_code == 202
    r = await client.post("/api/v1/users/password-reset", json={"email": "limit@example.com"})
    assert r.status_code == 429
    assert r.json()["code"] == "rate_limited"
    assert int(r.headers["retry-after"]) > 0


async def test_twenty_first_from_one_ip_is_429(client, monkeypatch):
    async def noop(email: str, ip: str) -> None:
        return None

    monkeypatch.setattr(account_settings, "send_reset", noop)
    for i in range(20):
        r = await client.post(
            "/api/v1/users/password-reset",
            headers={"x-client-ip": "198.51.100.10"},
            json={"email": f"user{i}@example.com"},
        )
        assert r.status_code == 202
    r = await client.post(
        "/api/v1/users/password-reset",
        headers={"x-client-ip": "198.51.100.10"},
        json={"email": "user20@example.com"},
    )
    assert r.status_code == 429
    assert r.json()["code"] == "rate_limited"
    assert int(r.headers["retry-after"]) > 0


async def test_web_names_the_visitor_with_its_secret(client, monkeypatch):
    async def noop(email: str, ip: str) -> None:
        return None

    monkeypatch.setattr(account_settings, "send_reset", noop)
    for i in range(21):
        r = await client.post(
            "/api/v1/users/password-reset",
            headers={
                "x-client-ip": "10.0.0.50",
                "X-Demo-Secret": "web-secret",
                "X-Demo-Visitor": f"203.0.113.{i}",
            },
            json={"email": f"v{i}@example.com"},
        )
        assert r.status_code == 202


async def test_wrong_secret_ignores_the_visitor_header(client, monkeypatch):
    async def noop(email: str, ip: str) -> None:
        return None

    monkeypatch.setattr(account_settings, "send_reset", noop)
    for i in range(20):
        r = await client.post(
            "/api/v1/users/password-reset",
            headers={
                "x-client-ip": "198.51.100.99",
                "X-Demo-Secret": "wrong-secret",
                "X-Demo-Visitor": f"203.0.113.{i}",
            },
            json={"email": f"w{i}@example.com"},
        )
        assert r.status_code == 202
    r = await client.post(
        "/api/v1/users/password-reset",
        headers={
            "x-client-ip": "198.51.100.99",
            "X-Demo-Secret": "wrong-secret",
            "X-Demo-Visitor": "203.0.113.20",
        },
        json={"email": "w20@example.com"},
    )
    assert r.status_code == 429
