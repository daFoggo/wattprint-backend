import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Notification

LIMIT = 50


async def list_notifications(db: AsyncSession, user_id: uuid.UUID) -> list[Notification]:
    """The caller's own rows, newest first."""
    q = (
        select(Notification)
        .where(Notification.user_id == user_id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(LIMIT)
    )
    return list((await db.scalars(q)).all())
