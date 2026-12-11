import json
import uuid

from sqlalchemy import select
from wattprint_common.demo import GUEST_DOMAIN

from account_service.database import SessionLocal
from account_service.models import AccountAudit


async def test_account_reflects_keycloak(client, make_member, kc_admin):
    member = await make_member()
    kc_admin.has_password = True
    kc_admin.totp = True
    kc_admin.google = True

    r = await client.get("/api/v1/users/me/account", headers=member.headers)
    assert r.status_code == 200
    body = r.json()
    assert body["has_password"] is True
    assert body["totp_enabled"] is True
    assert body["google_linked"] is True
    assert body["email_verified"] is True
    assert body["full_name"] == "Test User"


async def test_rename_splits_on_the_last_space(client, make_member, kc_admin):
    member = await make_member()
    r = await client.patch(
        "/api/v1/users/me",
        headers=member.headers,
        json={"full_name": "  Trần Văn An  "},
    )
    assert r.status_code == 200
    assert r.json()["full_name"] == "Trần Văn An"

    puts = [req for req in kc_admin.calls if req.method == "PUT" and "/users/" in req.url.path]
    assert len(puts) == 1
    payload = json.loads(puts[0].content)
    assert payload["firstName"] == "Trần Văn"
    assert payload["lastName"] == "An"

    me = await client.get("/api/v1/users/me", headers=member.headers)
    assert me.json()["full_name"] == "Trần Văn An"

    async with SessionLocal() as s:
        rows = (
            await s.scalars(
                select(AccountAudit).where(
                    AccountAudit.user_id == member.user_id,
                    AccountAudit.action == "name_changed",
                )
            )
        ).all()
        assert len(rows) == 1


async def test_rename_single_word_leaves_last_name_empty(client, make_member, kc_admin):
    member = await make_member()
    r = await client.patch(
        "/api/v1/users/me",
        headers=member.headers,
        json={"full_name": "An"},
    )
    assert r.status_code == 200
    puts = [req for req in kc_admin.calls if req.method == "PUT" and "/users/" in req.url.path]
    payload = json.loads(puts[-1].content)
    assert payload["firstName"] == "An"
    assert payload["lastName"] == ""


async def test_blank_name_is_422(client, make_member, kc_admin):
    member = await make_member()
    r = await client.patch(
        "/api/v1/users/me",
        headers=member.headers,
        json={"full_name": "   "},
    )
    assert r.status_code == 422
    assert r.json()["code"] == "validation_error"


async def test_rename_fails_cleanly_when_keycloak_is_down(client, make_member, kc_admin):
    member = await make_member()
    kc_admin.down = True
    r = await client.patch(
        "/api/v1/users/me",
        headers=member.headers,
        json={"full_name": "New Name"},
    )
    assert r.status_code == 503
    assert r.json()["code"] == "account_admin_unavailable"

    me = await client.get("/api/v1/users/me", headers=member.headers)
    assert me.json()["full_name"] == "Test User"


async def test_rename_with_keycloak_400_returns_422_with_reason(client, make_member, kc_admin):
    member = await make_member()
    kc_admin.update_user_error = (
        400,
        {
            "field": "firstName",
            "errorMessage": "error-person-name-invalid-character",
            "params": ["firstName"],
        },
    )
    r = await client.patch(
        "/api/v1/users/me",
        headers=member.headers,
        json={"full_name": "Hùng & Lan"},
    )
    assert r.status_code == 422
    assert r.json()["code"] == "validation_error"
    assert r.json()["detail"] == "error-person-name-invalid-character"

    me = await client.get("/api/v1/users/me", headers=member.headers)
    assert me.json()["full_name"] == "Test User"


async def test_guest_cannot_read_account_or_rename(client, make_token, kc_admin):
    guest_email = f"guest-{uuid.uuid4().hex[:8]}@{GUEST_DOMAIN}"
    headers = {"Authorization": f"Bearer {make_token(email=guest_email)}"}
    r1 = await client.get("/api/v1/users/me/account", headers=headers)
    r2 = await client.patch("/api/v1/users/me", headers=headers, json={"full_name": "Guest"})
    assert (r1.status_code, r1.json()["code"]) == (403, "guest_account")
    assert (r2.status_code, r2.json()["code"]) == (403, "guest_account")
