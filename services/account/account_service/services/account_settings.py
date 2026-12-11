"""Account settings services: audit trail, profile, sessions, credentials, email, password reset."""

import asyncio
import logging
import time
import uuid
from collections import defaultdict, deque
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.demo import GUEST_DOMAIN

from account_service.database import SessionLocal

from ..models import AccountAudit, User
from ..schemas.schema_account import AccountRead, SessionRead
from ..utils.exceptions import (
    AccountAdminUnavailableError,
    CodeInvalidError,
    EmailTakenError,
    LastCredentialError,
    PasswordPolicyRefusedError,
    ProfileValidationError,
    RateLimitedError,
    SessionNotFoundError,
)
from . import keycloak_admin, mail, step_up

log = logging.getLogger(__name__)

# shortcut: counts per API process (N workers allow N times as much); move to
# the database or Redis when the account service runs several workers.
RESET_EMAIL_PER_HOUR = 3
RESET_IP_PER_HOUR = 20
RESET_WINDOW_S = 3600
_reset_windows: defaultdict[str, deque[float]] = defaultdict(deque)


def check_reset_rate_limit(email: str, ip: str) -> None:
    """Enforce per-email (3/h) and per-IP (20/h) sliding windows for forgot password."""
    now = time.monotonic()
    for stale in [k for k, q in _reset_windows.items() if not q or now - q[-1] > RESET_WINDOW_S]:
        del _reset_windows[stale]
    windows = [(f"email:{email}", RESET_EMAIL_PER_HOUR)]
    if ip:
        windows.append((f"ip:{ip}", RESET_IP_PER_HOUR))
    for key, cap in windows:
        q = _reset_windows[key]
        while q and now - q[0] > RESET_WINDOW_S:
            q.popleft()
        if len(q) >= cap:
            raise RateLimitedError(headers={"Retry-After": str(RESET_WINDOW_S)})
    for key, _ in windows:
        _reset_windows[key].append(now)


async def audit(db: AsyncSession, user_id: uuid.UUID | None, action: str, ip: str) -> None:
    """Record a security/account action in the caller's transaction (no commit)."""
    db.add(AccountAudit(user_id=user_id, action=action, ip=ip))


async def read_account(user: User) -> AccountRead:
    assert user.keycloak_sub is not None
    rep, creds, idps = await asyncio.gather(
        keycloak_admin.get_user(user.keycloak_sub),
        keycloak_admin.credentials(user.keycloak_sub),
        keycloak_admin.federated_identities(user.keycloak_sub),
    )
    return AccountRead(
        email=rep.get("email") or user.email,
        email_verified=bool(rep.get("emailVerified", False)),
        full_name=user.full_name,
        has_password=any(c.get("type") == "password" for c in creds),
        totp_enabled=any(c.get("type") == "otp" for c in creds),
        google_linked=any(i.get("identityProvider") == "google" for i in idps),
    )


async def rename(db: AsyncSession, user: User, full_name: str, ip: str) -> User:
    assert user.keycloak_sub is not None
    if " " in full_name:
        first_name, last_name = full_name.rsplit(" ", 1)
    else:
        first_name, last_name = full_name, ""
    try:
        await keycloak_admin.update_user(
            user.keycloak_sub, {"firstName": first_name, "lastName": last_name}, allow_400=True
        )
    except keycloak_admin.UserValidationError as e:
        raise ProfileValidationError(e.message) from None
    user.full_name = full_name
    await audit(db, user.id, "name_changed", ip)
    await db.commit()
    await db.refresh(user)
    return user


def _from_ms(ms: int | float) -> datetime:
    return datetime.fromtimestamp(ms / 1000.0, tz=UTC)


async def list_sessions(user: User, sid: str | None) -> list[SessionRead]:
    assert user.keycloak_sub is not None
    raw = await keycloak_admin.sessions(user.keycloak_sub)
    items = [
        SessionRead(
            id=str(s["id"]),
            ip=str(s.get("ipAddress") or ""),
            started=_from_ms(s.get("start", 0)),
            last_access=_from_ms(s.get("lastAccess", 0)),
            clients=sorted(str(v) for v in (s.get("clients") or {}).values()),
            current=bool(sid and s["id"] == sid),
        )
        for s in raw
    ]
    items.sort(key=lambda s: s.last_access, reverse=True)
    return items


async def revoke_session(db: AsyncSession, user: User, session_id: str, ip: str) -> None:
    assert user.keycloak_sub is not None
    raw = await keycloak_admin.sessions(user.keycloak_sub)
    if not any(s.get("id") == session_id for s in raw):
        raise SessionNotFoundError
    await keycloak_admin.delete_session(session_id)
    await audit(db, user.id, "session_revoked", ip)
    await db.commit()


async def revoke_others(user: User, sid: str | None) -> int:
    assert user.keycloak_sub is not None
    if not sid:
        log.warning("revoke_others skipped: token missing sid claim")
        return 0
    raw = await keycloak_admin.sessions(user.keycloak_sub)
    other_ids = [str(s["id"]) for s in raw if s.get("id") and s["id"] != sid]
    for other_id in other_ids:
        await keycloak_admin.delete_session(other_id)
    return len(other_ids)


async def _revoke_others_with_retry(user: User, sid: str | None) -> bool:
    """Revoke all other sessions with one retry; returns True only when revocation completed."""
    if not sid:
        log.warning("revoke_others skipped: token missing sid claim")
        return False
    for attempt in range(2):
        try:
            await revoke_others(user, sid)
            return True
        except AccountAdminUnavailableError:
            if attempt == 0:
                log.warning("revoke_others failed on first try; retrying once")
    log.warning("revoke_others failed after retry; other sessions may remain active")
    return False


async def send_notice_mail(to: str, kind: mail.Kind, lang: str, **values: object) -> None:
    """Best-effort security notice sent in BackgroundTasks (never raises)."""
    try:
        await mail.send(to, kind, lang, **values)
    except Exception as e:
        log.warning("security notice mail (%s) failed: %s", kind, type(e).__name__)


async def change_password(
    db: AsyncSession, user: User, new_password: str, sid: str | None, ip: str
) -> tuple[str, bool]:
    """Reset password in Keycloak, revoke other sessions, audit and commit.

    Returns (mail_locale, sessions_revoked).
    """
    assert user.keycloak_sub is not None
    try:
        await keycloak_admin.reset_password(user.keycloak_sub, new_password)
    except keycloak_admin.PasswordPolicyError as e:
        raise PasswordPolicyRefusedError(e.message) from None
    locale = "vi"
    try:
        rep = await keycloak_admin.get_user(user.keycloak_sub)
        locale = keycloak_admin.user_locale(rep)
    except AccountAdminUnavailableError:
        log.warning("post-password-change locale lookup failed; defaulting to vi")
    sessions_revoked = await _revoke_others_with_retry(user, sid)
    await audit(db, user.id, "password_changed", ip)
    await db.commit()
    return locale, sessions_revoked


async def unlink_google(db: AsyncSession, user: User, ip: str) -> None:
    assert user.keycloak_sub is not None
    creds = await keycloak_admin.credentials(user.keycloak_sub)
    if not any(c.get("type") == "password" for c in creds):
        raise LastCredentialError
    await keycloak_admin.unlink_identity(user.keycloak_sub, "google")
    await audit(db, user.id, "google_unlinked", ip)
    await db.commit()


async def disable_totp(db: AsyncSession, user: User, ip: str) -> None:
    assert user.keycloak_sub is not None
    creds = await keycloak_admin.credentials(user.keycloak_sub)
    for cred in creds:
        if cred.get("type") == "otp" and cred.get("id"):
            await keycloak_admin.delete_credential(user.keycloak_sub, str(cred["id"]))
    await audit(db, user.id, "totp_removed", ip)
    await db.commit()


async def request_email_change(db: AsyncSession, user: User, new_email: str, ip: str) -> None:
    assert user.keycloak_sub is not None
    target = new_email.strip().lower()
    if target == user.email.lower():
        raise EmailTakenError
    taken_db = await db.scalar(select(User.id).where(User.email == target, User.id != user.id))
    if taken_db is not None:
        raise EmailTakenError
    if await keycloak_admin.find_by_email(target):
        raise EmailTakenError
    rep = await keycloak_admin.get_user(user.keycloak_sub)
    code = await step_up.issue_code(db, user, "email_change", target=target)
    try:
        await mail.send(target, "code", keycloak_admin.user_locale(rep), code=code)
    except Exception:
        await db.rollback()
        raise
    await audit(db, user.id, "email_change_requested", ip)
    await db.commit()


async def confirm_email_change(
    db: AsyncSession, user: User, code: str, sid: str | None, ip: str
) -> tuple[User, str, str, bool]:
    """Verify code, move email in Keycloak then DB (rolling Keycloak back on DB conflict).

    Consumes the verification code only when both Keycloak and the DB write succeed; a 409 or 503
    leaves the code usable while keeping the attempt counted.
    Returns (updated_user, old_email, mail_locale, sessions_revoked).
    """
    assert user.keycloak_sub is not None
    sub = user.keycloak_sub
    user_id = user.id

    row = await step_up.check_code(db, user_id, "email_change", code, consume=False)
    new_email = (row.target or "").strip().lower()
    if not new_email:
        raise CodeInvalidError(extra={"attempts_left": 0})
    # Claim the code before Keycloak sees the change. This claim rolls back if either write fails.
    await step_up.consume_code(db, row.id)
    await db.refresh(user)
    old_email = user.email

    rep = await keycloak_admin.get_user(sub)
    locale = keycloak_admin.user_locale(rep)
    await keycloak_admin.update_user(sub, {"email": new_email, "emailVerified": True})
    try:
        # Keep the code locked while undoing the Keycloak change on a local conflict.
        async with db.begin_nested():
            user.email = new_email
            await audit(db, user_id, "email_changed", ip)
    except IntegrityError:
        try:
            await keycloak_admin.update_user(
                sub, {"email": old_email, "emailVerified": rep.get("emailVerified", False)}
            )
        except Exception:
            log.exception("email confirm rollback in Keycloak failed for user %s", user_id)
        await db.rollback()
        raise EmailTakenError from None

    await db.commit()
    await db.refresh(user)
    sessions_revoked = await _revoke_others_with_retry(user, sid)
    return user, old_email, locale, sessions_revoked


async def send_reset(email: str, ip: str) -> None:
    """Background task for POST /users/password-reset: never reveals existence or raises."""
    normalized = email.strip().lower()
    try:
        if not normalized.endswith(f"@{GUEST_DOMAIN}"):
            matches = await keycloak_admin.find_by_email(normalized)
            for rep in matches:
                rep_email = str(rep.get("email") or "").lower()
                sub = rep.get("id")
                if sub and not rep_email.endswith(f"@{GUEST_DOMAIN}"):
                    await keycloak_admin.execute_actions_email(str(sub), ["UPDATE_PASSWORD"])
        async with SessionLocal() as db:
            user_id = await db.scalar(select(User.id).where(User.email == normalized))
            await audit(db, user_id, "password_reset_requested", ip)
            await db.commit()
    except Exception as e:
        log.warning("password reset task failed: %s", type(e).__name__)
