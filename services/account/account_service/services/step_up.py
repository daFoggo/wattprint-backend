"""Step-up identity verification: 6-digit mailed codes and single-use step-up tokens."""

import hashlib
import hmac
import secrets
import uuid
from datetime import timedelta
from typing import Literal

from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.base_model import utcnow

from ..models import AccountCode, User
from ..utils.exceptions import CodeInvalidError, RateLimitedError

Purpose = Literal["password", "email", "unlink_google", "totp_off", "delete"]
MAIL_PURPOSES = ("password", "email", "unlink_google", "totp_off", "delete", "email_change")

CODE_TTL = timedelta(minutes=10)
TOKEN_TTL = timedelta(minutes=5)
MAX_TRIES = 5
MAILS_PER_HOUR = 5
AUTH_TIME_MAX_AGE_S = 300


def hash_secret(user_id: uuid.UUID, purpose: str, secret: str) -> str:
    return hashlib.sha256(f"{user_id}:{purpose}:{secret}".encode()).hexdigest()


async def issue_code(db: AsyncSession, user: User, purpose: str, target: str | None = None) -> str:
    """Create a 6-digit code in the caller's transaction (no commit; rollback on mail failure)."""
    # Serialize concurrent code issuance per user so parallel requests cannot bypass the hourly cap.
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"),
        {"k": f"account_code:{user.id}"},
    )
    since = utcnow() - timedelta(hours=1)
    sent_last_hour = (
        await db.scalar(
            select(func.count())
            .select_from(AccountCode)
            .where(
                AccountCode.user_id == user.id,
                AccountCode.purpose.in_(MAIL_PURPOSES),
                AccountCode.created_at > since,
            )
        )
        or 0
    )
    if sent_last_hour >= MAILS_PER_HOUR:
        raise RateLimitedError(headers={"Retry-After": "3600"})

    now = utcnow()
    await db.execute(
        update(AccountCode)
        .where(
            AccountCode.user_id == user.id,
            AccountCode.purpose == purpose,
            AccountCode.used_at.is_(None),
        )
        .values(used_at=now)
    )
    code = f"{secrets.randbelow(10**6):06d}"
    db.add(
        AccountCode(
            user_id=user.id,
            purpose=purpose,
            target=target,
            code_hash=hash_secret(user.id, purpose, code),
            expires_at=now + CODE_TTL,
        )
    )
    await db.flush()
    return code


async def check_code(
    db: AsyncSession,
    user_id: uuid.UUID,
    purpose: str,
    code: str,
    *,
    consume: bool = True,
) -> AccountCode:
    """Verify the newest unused unexpired code with an atomic 5-try counter.

    When `consume=False`, commits the attempt increment without marking `used_at` so callers that
    perform external side effects (Keycloak) can consume the code atomically on final commit via
    `consume_code`.
    """
    now = utcnow()
    row_id = await db.scalar(
        select(AccountCode.id)
        .where(
            AccountCode.user_id == user_id,
            AccountCode.purpose == purpose,
            AccountCode.used_at.is_(None),
            AccountCode.expires_at > now,
        )
        .order_by(AccountCode.created_at.desc())
        .limit(1)
    )
    if row_id is None:
        raise CodeInvalidError(extra={"attempts_left": 0})

    updated = (
        await db.execute(
            update(AccountCode)
            .where(
                AccountCode.id == row_id,
                AccountCode.used_at.is_(None),
                AccountCode.expires_at > func.now(),
                AccountCode.attempts < MAX_TRIES,
            )
            .values(attempts=AccountCode.attempts + 1)
            .returning(AccountCode.attempts, AccountCode.code_hash)
        )
    ).first()
    if updated is None:
        raise CodeInvalidError(extra={"attempts_left": 0})

    attempts, expected_hash = updated
    if not hmac.compare_digest(expected_hash, hash_secret(user_id, purpose, code)):
        # Persist the failed attempt even though we raise 400.
        await db.commit()
        raise CodeInvalidError(extra={"attempts_left": max(0, MAX_TRIES - attempts)})

    if consume:
        await consume_code(db, row_id)
    else:
        await db.commit()

    row = await db.get(AccountCode, row_id)
    assert row is not None
    return row


async def consume_code(db: AsyncSession, code_id: uuid.UUID) -> None:
    """Atomically mark a verified code row used in the caller's transaction (no commit)."""
    claimed = await db.scalar(
        update(AccountCode)
        .where(
            AccountCode.id == code_id,
            AccountCode.used_at.is_(None),
            AccountCode.expires_at > func.now(),
        )
        .values(used_at=func.now())
        .returning(AccountCode.id)
    )
    if claimed is None:
        raise CodeInvalidError(extra={"attempts_left": 0})


async def issue_token(db: AsyncSession, user_id: uuid.UUID, purpose: Purpose) -> str:
    """Insert a single-use step-up token (5 min TTL) in the caller's transaction."""
    token = secrets.token_urlsafe(32)
    stored_purpose = f"step_up:{purpose}"
    db.add(
        AccountCode(
            user_id=user_id,
            purpose=stored_purpose,
            code_hash=hash_secret(user_id, stored_purpose, token),
            expires_at=utcnow() + TOKEN_TTL,
        )
    )
    await db.flush()
    return token


async def consume_token(db: AsyncSession, user_id: uuid.UUID, purpose: Purpose, token: str) -> bool:
    """Atomically mark a matching unused unexpired step-up token as used (no commit)."""
    stored_purpose = f"step_up:{purpose}"
    claimed = await db.scalar(
        update(AccountCode)
        .where(
            AccountCode.code_hash == hash_secret(user_id, stored_purpose, token),
            AccountCode.user_id == user_id,
            AccountCode.purpose == stored_purpose,
            AccountCode.used_at.is_(None),
            AccountCode.expires_at > func.now(),
        )
        .values(used_at=func.now())
        .returning(AccountCode.id)
    )
    return claimed is not None
