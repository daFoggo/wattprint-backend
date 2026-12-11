import asyncio
import uuid
from datetime import timedelta

from sqlalchemy import select, update
from wattprint_common.base_model import utcnow
from wattprint_common.demo import GUEST_DOMAIN

from account_service.database import SessionLocal
from account_service.models import AccountCode
from account_service.services import step_up as step_up_svc


async def test_code_is_mailed_and_exchanged_for_a_token(client, make_member, kc_admin, mailbox):
    member = await make_member()
    r = await client.post(
        "/api/v1/users/me/step-up",
        headers=member.headers,
        json={"purpose": "password"},
    )
    assert r.status_code == 202
    assert r.content == b""
    assert len(mailbox.sent) == 1
    to, kind, values = mailbox.sent[0]
    assert kind == "code"
    assert "@" in to
    code = values["code"]
    assert len(code) == 6 and code.isdigit()

    v = await client.post(
        "/api/v1/users/me/step-up/verify",
        headers=member.headers,
        json={"purpose": "password", "code": code},
    )
    assert v.status_code == 200
    body = v.json()
    assert body["expires_in"] == 300
    assert len(body["token"]) >= 40


async def test_wrong_code_counts_down_then_locks(client, make_member, kc_admin, mailbox):
    member = await make_member()
    r = await client.post(
        "/api/v1/users/me/step-up",
        headers=member.headers,
        json={"purpose": "password"},
    )
    assert r.status_code == 202
    code = mailbox.sent[0][2]["code"]
    wrong = "000000" if code != "000000" else "999999"

    for left in (4, 3, 2, 1, 0):
        v = await client.post(
            "/api/v1/users/me/step-up/verify",
            headers=member.headers,
            json={"purpose": "password", "code": wrong},
        )
        assert v.status_code == 400
        assert v.json()["code"] == "code_invalid"
        assert v.json()["attempts_left"] == left

    v = await client.post(
        "/api/v1/users/me/step-up/verify",
        headers=member.headers,
        json={"purpose": "password", "code": code},
    )
    assert v.status_code == 400
    assert v.json()["code"] == "code_invalid"


async def test_parallel_wrong_codes_never_exceed_five_tries(client, make_member, kc_admin, mailbox):
    member = await make_member()
    r = await client.post(
        "/api/v1/users/me/step-up",
        headers=member.headers,
        json={"purpose": "password"},
    )
    assert r.status_code == 202
    code = mailbox.sent[0][2]["code"]
    wrong = "000000" if code != "000000" else "999999"

    results = await asyncio.gather(
        *(
            client.post(
                "/api/v1/users/me/step-up/verify",
                headers=member.headers,
                json={"purpose": "password", "code": wrong},
            )
            for _ in range(10)
        )
    )
    assert all(res.status_code == 400 for res in results)
    async with SessionLocal() as s:
        row = await s.scalar(
            select(AccountCode)
            .where(AccountCode.user_id == member.user_id, AccountCode.purpose == "password")
            .order_by(AccountCode.created_at.desc())
        )
        assert row is not None
        assert row.attempts == 5


async def test_code_expires_after_ten_minutes(client, make_member, kc_admin, mailbox):
    member = await make_member()
    r = await client.post(
        "/api/v1/users/me/step-up",
        headers=member.headers,
        json={"purpose": "email"},
    )
    assert r.status_code == 202
    code = mailbox.sent[0][2]["code"]
    async with SessionLocal() as s, s.begin():
        await s.execute(
            update(AccountCode)
            .where(AccountCode.user_id == member.user_id, AccountCode.purpose == "email")
            .values(expires_at=utcnow() - timedelta(seconds=1))
        )
    v = await client.post(
        "/api/v1/users/me/step-up/verify",
        headers=member.headers,
        json={"purpose": "email", "code": code},
    )
    assert v.status_code == 400
    assert v.json()["code"] == "code_invalid"


async def test_code_is_bound_to_purpose(client, make_member, kc_admin, mailbox):
    member = await make_member()
    r = await client.post(
        "/api/v1/users/me/step-up",
        headers=member.headers,
        json={"purpose": "password"},
    )
    assert r.status_code == 202
    code = mailbox.sent[0][2]["code"]
    v = await client.post(
        "/api/v1/users/me/step-up/verify",
        headers=member.headers,
        json={"purpose": "delete", "code": code},
    )
    assert v.status_code == 400
    assert v.json()["code"] == "code_invalid"


async def test_sixth_mail_in_an_hour_is_rate_limited(client, make_member, kc_admin, mailbox):
    member = await make_member()
    for _ in range(5):
        r = await client.post(
            "/api/v1/users/me/step-up",
            headers=member.headers,
            json={"purpose": "password"},
        )
        assert r.status_code == 202
    r = await client.post(
        "/api/v1/users/me/step-up",
        headers=member.headers,
        json={"purpose": "password"},
    )
    assert r.status_code == 429
    assert r.json()["code"] == "rate_limited"
    assert int(r.headers["retry-after"]) > 0


async def test_parallel_step_up_mails_never_exceed_hourly_cap(
    client, make_member, kc_admin, mailbox
):
    member = await make_member()
    mailbox.delay = 0.03
    results = await asyncio.gather(
        *(
            client.post(
                "/api/v1/users/me/step-up",
                headers=member.headers,
                json={"purpose": "password"},
            )
            for _ in range(10)
        )
    )
    statuses = [r.status_code for r in results]
    assert statuses.count(202) == 5
    assert statuses.count(429) == 5
    assert len(mailbox.sent) == 5


async def test_totp_user_is_sent_to_the_browser(client, make_member, kc_admin, mailbox):
    member = await make_member()
    kc_admin.totp = True
    r = await client.post(
        "/api/v1/users/me/step-up",
        headers=member.headers,
        json={"purpose": "password"},
    )
    assert r.status_code == 409
    assert r.json()["code"] == "step_up_browser"
    assert mailbox.sent == []


async def test_guest_is_refused(client, make_token, kc_admin, mailbox):
    token = make_token(email=f"guest-{uuid.uuid4().hex[:8]}@{GUEST_DOMAIN}")
    r = await client.post(
        "/api/v1/users/me/step-up",
        headers={"Authorization": f"Bearer {token}"},
        json={"purpose": "password"},
    )
    assert r.status_code == 403
    assert r.json()["code"] == "guest_account"


async def test_consume_token_is_single_use(make_member):
    member = await make_member()
    async with SessionLocal() as s, s.begin():
        tok = await step_up_svc.issue_token(s, member.user_id, "password")

    async with SessionLocal() as s, s.begin():
        assert await step_up_svc.consume_token(s, member.user_id, "delete", tok) is False
        assert await step_up_svc.consume_token(s, member.user_id, "password", tok) is True

    async with SessionLocal() as s, s.begin():
        assert await step_up_svc.consume_token(s, member.user_id, "password", tok) is False

    # Expired token cannot be consumed
    async with SessionLocal() as s, s.begin():
        tok2 = await step_up_svc.issue_token(s, member.user_id, "password")
        await s.execute(
            update(AccountCode)
            .where(AccountCode.user_id == member.user_id, AccountCode.purpose == "step_up:password")
            .values(expires_at=utcnow() - timedelta(seconds=1))
        )
    async with SessionLocal() as s, s.begin():
        assert await step_up_svc.consume_token(s, member.user_id, "password", tok2) is False


async def test_mail_failure_is_503_and_not_counted(client, make_member, kc_admin, mailbox):
    member = await make_member()
    mailbox.fail = True
    r = await client.post(
        "/api/v1/users/me/step-up",
        headers=member.headers,
        json={"purpose": "password"},
    )
    assert r.status_code == 503
    assert r.json()["code"] == "mail_unavailable"
    async with SessionLocal() as s:
        rows = (
            await s.scalars(select(AccountCode).where(AccountCode.user_id == member.user_id))
        ).all()
        assert rows == []
