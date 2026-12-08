import uuid

from sqlalchemy import case, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.events import emit

from app.modules.home.api import Device

from ..models import Alert, AlertFeedback


async def list_alerts(
    session: AsyncSession, home_id: uuid.UUID, status: str | None, limit: int, offset: int = 0
) -> list[tuple[Alert, Device | None]]:
    """Unresolved first, then newest first."""
    q = (
        select(Alert, Device)
        .outerjoin(Device, Device.id == Alert.device_id)
        .where(Alert.home_id == home_id)
        .order_by(case((Alert.status == "resolved", 1), else_=0), Alert.ts.desc(), Alert.id)
        .limit(limit)
        .offset(offset)
    )
    if status:
        q = q.where(Alert.status == status)
    return [tuple(r) for r in await session.execute(q)]


async def count_alerts(session: AsyncSession, home_id: uuid.UUID, status: str | None) -> int:
    """All the home's alerts matching the same filter as `list_alerts`."""
    q = select(func.count()).select_from(Alert).where(Alert.home_id == home_id)
    if status:
        q = q.where(Alert.status == status)
    return await session.scalar(q) or 0


async def acknowledge(session: AsyncSession, home_id: uuid.UUID, alert_id: uuid.UUID) -> bool:
    """Open → acknowledged; False when the home has no such alert. Idempotent."""
    found = await session.scalar(
        select(Alert.id).where(Alert.id == alert_id, Alert.home_id == home_id)
    )
    if found is None:
        return False
    await session.execute(
        update(Alert)
        .where(Alert.id == alert_id, Alert.status == "open")
        .values(status="acknowledged")
    )
    await session.commit()
    return True


async def verdicts(
    session: AsyncSession, user_id: uuid.UUID, alert_ids: list[uuid.UUID]
) -> dict[uuid.UUID, str]:
    """The user's own verdict on each of these alerts."""
    if not alert_ids:
        return {}
    rows = await session.execute(
        select(AlertFeedback.alert_id, AlertFeedback.verdict).where(
            AlertFeedback.user_id == user_id, AlertFeedback.alert_id.in_(alert_ids)
        )
    )
    return {a: v for a, v in rows}


async def announce(session: AsyncSession, home_id: uuid.UUID, dedup_key: str) -> None:
    """Emit energy.alert.opened the first time the home's open alert is worth a notification
    (tier_near, or warning and up). notified_at is the already-emitted mark, set in the same
    statement, so an alert that rises from info to warning emits once, when it rises, and never
    again. Call it in the transaction that wrote the alert."""
    row = (
        (
            await session.execute(
                text(
                    "UPDATE public.tb_alert a SET notified_at = now() "
                    "WHERE a.home_id = :h AND a.dedup_key = :k AND a.status = 'open' "
                    "AND a.notified_at IS NULL "
                    "AND (a.kind = 'tier_near' OR a.severity IN ('warning', 'critical')) "
                    "RETURNING a.id, a.kind, a.severity, a.device_id, a.payload"
                ),
                {"h": home_id, "k": dedup_key},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        return
    device = row["device_id"] and await session.scalar(
        text("SELECT name FROM public.tb_device WHERE id = :d"), {"d": row["device_id"]}
    )
    owner = None
    if watch_id := row["payload"].get("watch_id"):
        owner = await session.scalar(
            text("SELECT user_id FROM public.tb_watch WHERE id = :w"), {"w": uuid.UUID(watch_id)}
        )
    await emit(
        session,
        "energy.alert.opened",
        {
            "alert_id": row["id"],
            "home_id": home_id,
            "kind": row["kind"],
            "severity": row["severity"],
            "device_name": device,
            "payload": row["payload"],
            "dedup_key": dedup_key,
            "watch_owner_id": owner,
        },
    )
