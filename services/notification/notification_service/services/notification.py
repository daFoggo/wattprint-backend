import json
import uuid

from sqlalchemy import case, delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.exceptions import ConflictError, NotFoundError

from ..models import DeviceToken, Notification
from . import clients

LIMIT = 50
USER_CHANNELS = ("email", "push")


async def list_notifications(db: AsyncSession, user_id: uuid.UUID) -> list[Notification]:
    """The caller's own notifications, one row per event (push preferred), newest first."""
    ranked = (
        select(
            Notification.id,
            func.row_number()
            .over(
                partition_by=(Notification.kind, Notification.ref),
                order_by=(
                    case((Notification.channel == "push", 0), else_=1),
                    Notification.created_at.desc(),
                    Notification.id.desc(),
                ),
            )
            .label("rn"),
        )
        .where(Notification.user_id == user_id, Notification.channel.in_(USER_CHANNELS))
        .subquery()
    )
    q = (
        select(Notification)
        .join(ranked, Notification.id == ranked.c.id)
        .where(ranked.c.rn == 1)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(LIMIT)
    )
    return list((await db.scalars(q)).all())


async def register_device(db: AsyncSession, user_id: uuid.UUID, token: str, platform: str) -> None:
    """Register or transfer a device token to the caller."""
    await db.execute(
        insert(DeviceToken)
        .values(token=token, user_id=user_id, platform=platform)
        .on_conflict_do_update(
            index_elements=[DeviceToken.token],
            set_={"user_id": user_id, "platform": platform, "updated_at": func.now()},
        )
    )
    await db.commit()


async def unregister_device(db: AsyncSession, user_id: uuid.UUID, token: str) -> None:
    """Remove a device token only if it belongs to the caller."""
    await db.execute(
        delete(DeviceToken).where(DeviceToken.token == token, DeviceToken.user_id == user_id)
    )
    await db.commit()


async def mark_read(db: AsyncSession, user_id: uuid.UUID, notification_id: uuid.UUID) -> None:
    """Mark one notification and its sibling channel rows for the same event read."""
    row = (
        await db.execute(
            select(Notification.kind, Notification.ref).where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
                Notification.channel.in_(USER_CHANNELS),
            )
        )
    ).first()
    if row is None:
        raise NotFoundError("Notification not found", code="notification_not_found")
    await db.execute(
        update(Notification)
        .where(
            Notification.user_id == user_id,
            Notification.kind == row.kind,
            Notification.ref == row.ref,
            Notification.channel.in_(USER_CHANNELS),
            Notification.read_at.is_(None),
        )
        .values(read_at=func.now())
    )
    await db.commit()


async def mark_all_read(db: AsyncSession, user_id: uuid.UUID) -> int:
    """Mark all unread notifications of the caller read; how many it was."""
    result = await db.execute(
        update(Notification)
        .where(
            Notification.user_id == user_id,
            Notification.channel.in_(USER_CHANNELS),
            Notification.read_at.is_(None),
        )
        .values(read_at=func.now())
    )
    await db.commit()
    return result.rowcount


async def send_test(db: AsyncSession, user_id: uuid.UUID, idempotency_key: str) -> dict:
    """Queue one test mail (and push if the caller has a device); repeat returns the same body."""
    key = f"{user_id}:{idempotency_key}"
    stored = await db.scalar(text("SELECT response FROM tb_idempotency WHERE key = :k"), {"k": key})
    if stored:
        return stored
    rec = await clients.recipient(user_id)
    if rec is None or not rec["active"] or not rec["email_consent"]:
        raise ConflictError("Email consent is needed first", code="no_email_consent")
    title = "WattPrint: thư thử"
    body = "Thư thử từ WattPrint: email của bạn hoạt động."
    nid = await db.scalar(
        insert(Notification)
        .values(
            kind="test",
            channel="email",
            target=f"user:{user_id}",
            user_id=user_id,
            ref=idempotency_key,
            title=title,
            body=body,
            payload={"subject": title, "body": body + "\n"},
        )
        .on_conflict_do_nothing()
        .returning(Notification.id)
    ) or await db.scalar(
        select(Notification.id).where(
            Notification.user_id == user_id,
            Notification.channel == "email",
            Notification.kind == "test",
            Notification.ref == idempotency_key,
        )
    )
    has_device = await db.scalar(
        select(DeviceToken.token).where(DeviceToken.user_id == user_id).limit(1)
    )
    if has_device is not None:
        push_body = "Thông báo thử từ WattPrint: máy của bạn nhận được thông báo."
        await db.execute(
            insert(Notification)
            .values(
                kind="test",
                channel="push",
                target=f"user:{user_id}",
                user_id=user_id,
                ref=idempotency_key,
                title=title,
                body=push_body,
                payload={"title": title, "body": push_body},
            )
            .on_conflict_do_nothing()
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
