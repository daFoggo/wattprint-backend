import asyncio
import json
import uuid

from sqlalchemy import delete, select

from account_service.database import SessionLocal
from account_service.models import AccountCode, User
from account_service.services import keycloak_admin


async def test_email_change_mails_a_code_to_the_new_address(
    client, make_member, kc_admin, mailbox, step_up
):
    member = await make_member()
    new_email = f"new-{uuid.uuid4().hex[:8]}@example.com"
    proof = await step_up(member, "email")

    r = await client.post(
        "/api/v1/users/me/email",
        headers={**member.headers, **proof},
        json={"new_email": new_email.upper()},
    )
    assert r.status_code == 202
    assert len(mailbox.sent) == 1
    to, kind, values = mailbox.sent[0]
    assert to == new_email
    assert kind == "code"
    assert len(values["code"]) == 6


async def test_taken_email_is_409(client, make_member, kc_admin, mailbox, step_up):
    member = await make_member()
    other = await make_member()
    other_email = (await client.get("/api/v1/users/me", headers=other.headers)).json()["email"]
    own_email = (await client.get("/api/v1/users/me", headers=member.headers)).json()["email"]

    proof = await step_up(member, "email")
    # Same as current email -> 409 (and step-up token not burned)
    r_same = await client.post(
        "/api/v1/users/me/email",
        headers={**member.headers, **proof},
        json={"new_email": own_email},
    )
    assert (r_same.status_code, r_same.json()["code"]) == (409, "email_taken")

    # Another tb_users row -> 409
    r_db = await client.post(
        "/api/v1/users/me/email",
        headers={**member.headers, **proof},
        json={"new_email": other_email},
    )
    assert (r_db.status_code, r_db.json()["code"]) == (409, "email_taken")

    # Taken only in Keycloak -> 409
    kc_only = f"kconly-{uuid.uuid4().hex[:8]}@example.com"
    kc_admin.users["other-sub"] = {"id": "other-sub", "email": kc_only, "username": kc_only}
    r_kc = await client.post(
        "/api/v1/users/me/email",
        headers={**member.headers, **proof},
        json={"new_email": kc_only},
    )
    assert (r_kc.status_code, r_kc.json()["code"]) == (409, "email_taken")
    assert mailbox.sent == []


async def test_confirm_moves_keycloak_then_the_database(
    client, make_token, kc_admin, mailbox, step_up
):
    old_email = f"old-{uuid.uuid4().hex[:8]}@example.com"
    new_email = f"moved-{uuid.uuid4().hex[:8]}@example.com"
    token = make_token(email=old_email, sid="s1")
    headers = {"Authorization": f"Bearer {token}"}
    me = await client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    member_stub = type("M", (), {"user_id": uuid.UUID(me.json()["id"])})()

    kc_admin.sessions = [
        {"id": "s1", "ipAddress": "1.1.1.1", "start": 1000, "lastAccess": 2000, "clients": {}},
        {"id": "s2", "ipAddress": "2.2.2.2", "start": 1000, "lastAccess": 2000, "clients": {}},
    ]

    proof = await step_up(member_stub, "email")
    req = await client.post(
        "/api/v1/users/me/email",
        headers={**headers, **proof},
        json={"new_email": new_email},
    )
    assert req.status_code == 202
    code = mailbox.sent[0][2]["code"]

    conf = await client.post(
        "/api/v1/users/me/email/confirm",
        headers=headers,
        json={"code": code},
    )
    assert conf.status_code == 200
    assert conf.json()["email"] == new_email
    assert conf.json()["sessions_revoked"] is True

    puts = [r for r in kc_admin.calls if r.method == "PUT" and "/users/" in r.url.path]
    assert len(puts) == 1
    put_body = json.loads(puts[0].content)
    assert put_body["email"] == new_email
    assert put_body["emailVerified"] is True

    me_after = await client.get("/api/v1/users/me", headers=headers)
    assert me_after.json()["email"] == new_email

    assert kc_admin.deleted_sessions == ["s2"]
    notice = [m for m in mailbox.sent if m[1] == "email_changed"]
    assert len(notice) == 1
    assert notice[0][0] == old_email
    assert notice[0][2]["new_email"] == new_email


async def test_parallel_confirmations_change_keycloak_email_once(
    client, make_member, kc_admin, mailbox, step_up, monkeypatch
):
    member = await make_member()
    new_email = f"parallel-{uuid.uuid4().hex[:8]}@example.com"
    proof = await step_up(member, "email")
    requested = await client.post(
        "/api/v1/users/me/email",
        headers={**member.headers, **proof},
        json={"new_email": new_email},
    )
    assert requested.status_code == 202
    code = mailbox.sent[0][2]["code"]

    update_user = keycloak_admin.update_user

    async def delayed_update(*args, **kwargs):
        await asyncio.sleep(0.05)
        await update_user(*args, **kwargs)

    monkeypatch.setattr(keycloak_admin, "update_user", delayed_update)
    results = await asyncio.gather(
        *(
            client.post(
                "/api/v1/users/me/email/confirm",
                headers=member.headers,
                json={"code": code},
            )
            for _ in range(2)
        )
    )

    puts = [r for r in kc_admin.calls if r.method == "PUT" and "/users/" in r.url.path]
    assert [json.loads(r.content)["email"] for r in puts] == [new_email]
    assert sorted(r.status_code for r in results) == [200, 400]


async def test_db_conflict_rolls_keycloak_back(client, make_member, kc_admin, mailbox, step_up):
    member = await make_member()
    old_email = (await client.get("/api/v1/users/me", headers=member.headers)).json()["email"]
    new_email = f"race-{uuid.uuid4().hex[:8]}@example.com"

    proof = await step_up(member, "email")
    req = await client.post(
        "/api/v1/users/me/email",
        headers={**member.headers, **proof},
        json={"new_email": new_email},
    )
    assert req.status_code == 202
    code = mailbox.sent[0][2]["code"]

    # Another user claims `new_email` in tb_users between request and confirm.
    async with SessionLocal() as s, s.begin():
        s.add(User(email=new_email, full_name="Racer", keycloak_sub=str(uuid.uuid4())))

    conf = await client.post(
        "/api/v1/users/me/email/confirm",
        headers=member.headers,
        json={"code": code},
    )
    assert conf.status_code == 409
    assert conf.json()["code"] == "email_taken"

    puts = [r for r in kc_admin.calls if r.method == "PUT" and "/users/" in r.url.path]
    assert len(puts) == 2
    assert json.loads(puts[0].content)["email"] == new_email
    rollback_body = json.loads(puts[1].content)
    assert rollback_body["email"] == old_email
    assert rollback_body["emailVerified"] is True

    me_after = await client.get("/api/v1/users/me", headers=member.headers)
    assert me_after.json()["email"] == old_email

    # Code remained usable (not marked used), while the attempt was still counted.
    async with SessionLocal() as s:
        row = await s.scalar(
            select(AccountCode)
            .where(AccountCode.user_id == member.user_id, AccountCode.purpose == "email_change")
            .order_by(AccountCode.created_at.desc())
        )
        assert row is not None
        assert row.used_at is None
        assert row.attempts == 1

    # Once the conflict clears, the same code still completes the change.
    async with SessionLocal() as s, s.begin():
        await s.execute(delete(User).where(User.email == new_email))
    retry = await client.post(
        "/api/v1/users/me/email/confirm",
        headers=member.headers,
        json={"code": code},
    )
    assert retry.status_code == 200
    assert retry.json()["email"] == new_email


async def test_confirm_keeps_code_usable_on_keycloak_503_and_counts_attempt(
    client, make_member, kc_admin, mailbox, step_up
):
    member = await make_member()
    new_email = f"retry503-{uuid.uuid4().hex[:8]}@example.com"
    proof = await step_up(member, "email")
    r = await client.post(
        "/api/v1/users/me/email",
        headers={**member.headers, **proof},
        json={"new_email": new_email},
    )
    assert r.status_code == 202
    code = mailbox.sent[0][2]["code"]

    kc_admin.update_user_error = (500, {"error": "down"})
    fail = await client.post(
        "/api/v1/users/me/email/confirm",
        headers=member.headers,
        json={"code": code},
    )
    assert fail.status_code == 503
    async with SessionLocal() as s:
        row = await s.scalar(
            select(AccountCode)
            .where(AccountCode.user_id == member.user_id, AccountCode.purpose == "email_change")
            .order_by(AccountCode.created_at.desc())
        )
        assert row is not None
        assert row.used_at is None
        assert row.attempts == 1

    kc_admin.update_user_error = None
    ok = await client.post(
        "/api/v1/users/me/email/confirm",
        headers=member.headers,
        json={"code": code},
    )
    assert ok.status_code == 200
    assert ok.json()["email"] == new_email


async def test_confirm_reports_unrevoked_sessions_truthfully(
    client, make_token, kc_admin, mailbox, step_up
):
    old_email = f"old2-{uuid.uuid4().hex[:8]}@example.com"
    new_email = f"new2-{uuid.uuid4().hex[:8]}@example.com"
    token = make_token(email=old_email, sid="s1")
    headers = {"Authorization": f"Bearer {token}"}
    me = await client.get("/api/v1/users/me", headers=headers)
    member_stub = type("M", (), {"user_id": uuid.UUID(me.json()["id"])})()
    proof = await step_up(member_stub, "email")
    req = await client.post(
        "/api/v1/users/me/email",
        headers={**headers, **proof},
        json={"new_email": new_email},
    )
    assert req.status_code == 202
    code = mailbox.sent[0][2]["code"]

    kc_admin.sessions_failures = 2
    conf = await client.post(
        "/api/v1/users/me/email/confirm",
        headers=headers,
        json={"code": code},
    )
    assert conf.status_code == 200
    assert conf.json()["email"] == new_email
    assert conf.json()["sessions_revoked"] is False
    notice = [m for m in mailbox.sent if m[1] == "email_changed"]
    assert len(notice) == 1
    assert notice[0][2]["sessions_revoked"] is False


async def test_wrong_confirm_code_is_400(client, make_member, kc_admin, mailbox, step_up):
    member = await make_member()
    new_email = f"wrong-{uuid.uuid4().hex[:8]}@example.com"
    proof = await step_up(member, "email")
    r = await client.post(
        "/api/v1/users/me/email",
        headers={**member.headers, **proof},
        json={"new_email": new_email},
    )
    assert r.status_code == 202
    code = mailbox.sent[0][2]["code"]
    wrong = "000000" if code != "000000" else "999999"

    conf = await client.post(
        "/api/v1/users/me/email/confirm",
        headers=member.headers,
        json={"code": wrong},
    )
    assert conf.status_code == 400
    assert conf.json()["code"] == "code_invalid"
    assert conf.json()["attempts_left"] == 4
