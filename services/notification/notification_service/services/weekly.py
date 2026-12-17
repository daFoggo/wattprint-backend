"""Monday 08:00 ICT: queue last week's summary for each member who asked, once per week."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta, timezone

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert

from notification_service.settings import settings

from ..database import SessionLocal
from ..models import DeviceToken, Notification, Preference
from . import clients
from .templates import weekly_summary_text, weekly_text

log = logging.getLogger("notification.weekly")
ICT = timezone(timedelta(hours=7))
HOUR = 8
INTERVAL_S = 300


async def _queue(user_id: uuid.UUID, year: int, week: int, now: datetime) -> None:
    async with SessionLocal() as s:
        done = await s.scalar(
            text(
                "SELECT 1 FROM tb_notification WHERE user_id = :u AND kind = 'weekly' "
                "AND ref LIKE :r"
            ),
            {"u": user_id, "r": f"{year}-W{week:02d}:%"},
        )
    if done:
        return
    rec = await clients.recipient(user_id)
    if not rec or not rec["active"] or rec["role"] == "viewer":
        return
    home_id = rec["home_id"]
    if home_id is None:  # no home, no summary (and no 422 from energy)
        return
    r = await clients.energy().request(
        "GET",
        f"/internal/homes/{home_id}/weekly-summary",
        params={"week": f"{year}-W{week:02d}", "user_id": str(user_id)},  # their plan, if any
    )
    r.raise_for_status()
    summary = r.json()
    link = f"{settings.dashboard_url}/dashboard"
    subject, email_body = weekly_text(summary, rec["home_name"], link)
    title, body = weekly_summary_text(summary, rec["home_name"])
    ref = f"{year}-W{week:02d}:{home_id}"
    async with SessionLocal() as s, s.begin():
        has_device = (
            await s.scalar(select(DeviceToken.token).where(DeviceToken.user_id == user_id).limit(1))
            is not None
        )
        has_email = bool(rec["email_consent"])
        if has_email:
            await s.execute(
                insert(Notification)
                .values(
                    kind="weekly",
                    channel="email",
                    target=f"user:{user_id}",
                    user_id=user_id,
                    ref=ref,
                    title=title,
                    body=body,
                    nav_target="stats",
                    payload={"subject": subject, "body": email_body},
                    next_attempt_at=now,
                )
                .on_conflict_do_nothing()
            )
        if has_device:
            await s.execute(
                insert(Notification)
                .values(
                    kind="weekly",
                    channel="push",
                    target=f"user:{user_id}",
                    user_id=user_id,
                    ref=ref,
                    title=title,
                    body=body,
                    nav_target="stats",
                    payload={"title": title, "body": body},
                    next_attempt_at=now,
                )
                .on_conflict_do_nothing()
            )
        elif not has_email:
            await s.execute(
                insert(Notification)
                .values(
                    kind="weekly",
                    channel="push",
                    target=f"user:{user_id}",
                    user_id=user_id,
                    ref=ref,
                    title=title,
                    body=body,
                    nav_target="stats",
                    status="SKIPPED",
                    payload={"title": title, "body": body},
                    next_attempt_at=now,
                )
                .on_conflict_do_nothing()
            )


async def run_once(now: datetime | None = None) -> None:
    now = now or datetime.now(UTC)
    local = now.astimezone(ICT)
    if local.weekday() != 0 or local.hour < HOUR:
        return
    year, week, _ = local.isocalendar()
    async with SessionLocal() as s:
        users = list(await s.scalars(select(Preference.user_id).where(Preference.weekly_summary)))
    for user_id in users:
        try:
            await _queue(user_id, year, week, now)
        except Exception as e:  # one user never stops the others; the next tick tries again
            log.warning("weekly summary for %s not queued: %s", user_id, type(e).__name__)


async def run_forever() -> None:
    while True:
        try:
            await run_once()
        except Exception:
            log.exception("weekly pass failed")
        await asyncio.sleep(INTERVAL_S)
