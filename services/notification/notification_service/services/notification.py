import json
import uuid

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.exceptions import ConflictError

from ..models import Notification
from . import clients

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


async def send_test(db: AsyncSession, user_id: uuid.UUID, idempotency_key: str) -> dict:
    """Queue one test mail for the caller; the same key answers the same response."""
    key = f"{user_id}:{idempotency_key}"
    stored = await db.scalar(text("SELECT response FROM tb_idempotency WHERE key = :k"), {"k": key})
    if stored:
        return stored
    rec = await clients.recipient(user_id)
    if rec is None or not rec["active"] or not rec["email_consent"]:
        raise ConflictError("Email consent is needed first", code="no_email_consent")
    nid = await db.scalar(
        insert(Notification)
        .values(
            kind="test",
            channel="email",
            target=f"user:{user_id}",
            user_id=user_id,
            ref=idempotency_key,
            payload={
                "subject": "WattPrint: thư thử",
                "body": "Thư thử từ WattPrint: email của bạn hoạt động.\n",
            },
        )
        .on_conflict_do_nothing()
        .returning(Notification.id)
    ) or await db.scalar(
        select(Notification.id).where(
            Notification.user_id == user_id,
            Notification.kind == "test",
            Notification.ref == idempotency_key,
        )
    )
    response = {"id": str(nid), "status": "PENDING"}
    await db.execute(
        text(
            "INSERT INTO tb_idempotency (key, response) VALUES (:k, CAST(:r AS jsonb)) "
            "ON CONFLICT DO NOTHING"
        ),
        {"k": key, "r": json.dumps(response)},
    )
    await db.commit()
    return response
