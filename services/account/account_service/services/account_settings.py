"""Account settings services: audit trail, profile, sessions, credentials, email, password reset."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from ..models import AccountAudit


async def audit(db: AsyncSession, user_id: uuid.UUID | None, action: str, ip: str) -> None:
    """Record a security/account action in the caller's transaction (no commit)."""
    db.add(AccountAudit(user_id=user_id, action=action, ip=ip))
