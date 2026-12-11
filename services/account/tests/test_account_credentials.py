import json
import time


async def test_password_without_proof_is_403(client, make_member, kc_admin, mailbox):
    member = await make_member()
    r = await client.put(
        "/api/v1/users/me/password",
        headers=member.headers,
        json={"new_password": "New-Password-2026!"},
    )
    assert r.status_code == 403
    assert r.json()["code"] == "step_up_required"
    assert not any("reset-password" in req.url.path for req in kc_admin.calls)


async def test_password_change_revokes_other_sessions_and_mails(
    client, make_token, kc_admin, mailbox, step_up
):
    token = make_token(sid="s1")
    headers = {"Authorization": f"Bearer {token}"}
    me = await client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    import uuid

    member_stub = type("M", (), {"user_id": uuid.UUID(me.json()["id"])})()
    proof = await step_up(member_stub, "password")

    kc_admin.sessions = [
        {"id": "s1", "ipAddress": "1.1.1.1", "start": 1000, "lastAccess": 2000, "clients": {}},
        {"id": "s2", "ipAddress": "2.2.2.2", "start": 1000, "lastAccess": 2000, "clients": {}},
    ]

    r = await client.put(
        "/api/v1/users/me/password",
        headers={**headers, **proof},
        json={"new_password": "Strong-Password-2026!"},
    )
    assert r.status_code == 200
    assert r.json() == {"sessions_revoked": True}
    resets = [req for req in kc_admin.calls if req.url.path.endswith("/reset-password")]
    assert len(resets) == 1
    body = json.loads(resets[0].content)
    assert body["temporary"] is False
    assert body["value"] == "Strong-Password-2026!"
    assert kc_admin.deleted_sessions == ["s2"]
    notice = [m for m in mailbox.sent if m[1] == "password_changed"]
    assert len(notice) == 1
    assert notice[0][2].get("sessions_revoked", True) is True


async def test_password_change_retries_session_revoke_once(
    client, make_token, kc_admin, mailbox, step_up
):
    import uuid

    token = make_token(sid="s1")
    headers = {"Authorization": f"Bearer {token}"}
    me = await client.get("/api/v1/users/me", headers=headers)
    member_stub = type("M", (), {"user_id": uuid.UUID(me.json()["id"])})()
    proof = await step_up(member_stub, "password")
    kc_admin.sessions = [
        {"id": "s1", "ipAddress": "1.1.1.1", "start": 1000, "lastAccess": 2000, "clients": {}},
        {"id": "s2", "ipAddress": "2.2.2.2", "start": 1000, "lastAccess": 2000, "clients": {}},
    ]
    kc_admin.sessions_failures = 1

    r = await client.put(
        "/api/v1/users/me/password",
        headers={**headers, **proof},
        json={"new_password": "Strong-Password-2026!"},
    )
    assert r.status_code == 200
    assert r.json() == {"sessions_revoked": True}
    assert kc_admin.deleted_sessions == ["s2"]


async def test_password_change_reports_unrevoked_sessions_truthfully(
    client, make_token, kc_admin, mailbox, step_up
):
    import uuid

    token = make_token(sid="s1")
    headers = {"Authorization": f"Bearer {token}"}
    me = await client.get("/api/v1/users/me", headers=headers)
    member_stub = type("M", (), {"user_id": uuid.UUID(me.json()["id"])})()
    proof = await step_up(member_stub, "password")
    kc_admin.sessions_failures = 2

    r = await client.put(
        "/api/v1/users/me/password",
        headers={**headers, **proof},
        json={"new_password": "Strong-Password-2026!"},
    )
    assert r.status_code == 200
    assert r.json() == {"sessions_revoked": False}
    notice = [m for m in mailbox.sent if m[1] == "password_changed"]
    assert len(notice) == 1
    assert notice[0][2]["sessions_revoked"] is False


async def test_policy_refusal_is_422_with_keycloaks_reason(
    client, make_member, kc_admin, mailbox, step_up
):
    member = await make_member()
    kc_admin.password_error = (
        "invalidPasswordMinLengthMessage",
        "Invalid password: minimum length 12.",
    )
    proof = await step_up(member, "password")
    r = await client.put(
        "/api/v1/users/me/password",
        headers={**member.headers, **proof},
        json={"new_password": "short"},
    )
    assert r.status_code == 422
    assert r.json()["code"] == "password_policy"
    assert r.json()["detail"] == "Invalid password: minimum length 12."


async def test_policy_refusal_keeps_the_step_up_token(
    client, make_member, kc_admin, mailbox, step_up
):
    member = await make_member()
    proof = await step_up(member, "password")

    kc_admin.password_error = ("policy", "Too short")
    r1 = await client.put(
        "/api/v1/users/me/password",
        headers={**member.headers, **proof},
        json={"new_password": "short"},
    )
    assert r1.status_code == 422

    # Same step-up token still works once Keycloak accepts the password.
    kc_admin.password_error = None
    r2 = await client.put(
        "/api/v1/users/me/password",
        headers={**member.headers, **proof},
        json={"new_password": "Valid-Password-2026!"},
    )
    assert r2.status_code == 200


async def test_token_for_another_purpose_is_refused(
    client, make_member, kc_admin, mailbox, step_up
):
    member = await make_member()
    proof = await step_up(member, "delete")
    r = await client.put(
        "/api/v1/users/me/password",
        headers={**member.headers, **proof},
        json={"new_password": "Valid-Password-2026!"},
    )
    assert r.status_code == 403
    assert r.json()["code"] == "step_up_required"


async def test_fresh_auth_time_is_proof(client, make_token, kc_admin, mailbox):
    token = make_token(auth_time=int(time.time()) - 60, sid="s1")
    r = await client.put(
        "/api/v1/users/me/password",
        headers={"Authorization": f"Bearer {token}"},
        json={"new_password": "Valid-Password-2026!"},
    )
    assert r.status_code == 200
    assert r.json() == {"sessions_revoked": True}


async def test_stale_auth_time_is_not(client, make_token, kc_admin, mailbox):
    token = make_token(auth_time=int(time.time()) - 400)
    r = await client.put(
        "/api/v1/users/me/password",
        headers={"Authorization": f"Bearer {token}"},
        json={"new_password": "Valid-Password-2026!"},
    )
    assert r.status_code == 403
    assert r.json()["code"] == "step_up_required"


async def test_a_token_works_once(client, make_member, kc_admin, mailbox, step_up):
    member = await make_member()
    proof = await step_up(member, "password")
    r1 = await client.put(
        "/api/v1/users/me/password",
        headers={**member.headers, **proof},
        json={"new_password": "First-Password-2026!"},
    )
    assert r1.status_code == 200
    r2 = await client.put(
        "/api/v1/users/me/password",
        headers={**member.headers, **proof},
        json={"new_password": "Second-Password-2026!"},
    )
    assert r2.status_code == 403
    assert r2.json()["code"] == "step_up_required"


async def test_unlink_google_without_password_is_409(client, make_member, kc_admin, step_up):
    member = await make_member()
    kc_admin.has_password = False
    kc_admin.google = True
    proof = await step_up(member, "unlink_google")
    r = await client.delete(
        "/api/v1/users/me/identities/google",
        headers={**member.headers, **proof},
    )
    assert r.status_code == 409
    assert r.json()["code"] == "last_credential"
    assert kc_admin.unlinked == []


async def test_unlink_google(client, make_member, kc_admin, step_up):
    member = await make_member()
    kc_admin.has_password = True
    kc_admin.google = True
    proof = await step_up(member, "unlink_google")
    r = await client.delete(
        "/api/v1/users/me/identities/google",
        headers={**member.headers, **proof},
    )
    assert r.status_code == 204
    assert kc_admin.unlinked == ["google"]


async def test_totp_off_removes_every_otp_credential(client, make_member, kc_admin, step_up):
    member = await make_member()
    kc_admin.creds = [
        {"id": "pw", "type": "password"},
        {"id": "otp-a", "type": "otp"},
        {"id": "otp-b", "type": "otp"},
    ]
    proof = await step_up(member, "totp_off")
    r = await client.delete(
        "/api/v1/users/me/totp",
        headers={**member.headers, **proof},
    )
    assert r.status_code == 204
    assert set(kc_admin.deleted_creds) == {"otp-a", "otp-b"}
