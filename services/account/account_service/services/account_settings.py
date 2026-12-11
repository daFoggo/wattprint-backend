"""Account settings services: audit trail, profile, sessions, credentials, email, password reset."""

import asyncio
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from ..models import AccountAudit, User
from ..schemas.schema_account import AccountRead
from . import keycloak_admin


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
    await keycloak_admin.update_user(
        user.keycloak_sub, {"firstName": first_name, "lastName": last_name}
    )
    user.full_name = full_name
    await audit(db, user.id, "name_changed", ip)
    await db.commit()
    await db.refresh(user)
    return user
