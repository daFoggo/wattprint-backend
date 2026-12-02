"""Phase 1: events become rows, nothing else. No call to another service happens here."""

from datetime import UTC, datetime, timedelta, timezone

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Notification

ICT = timezone(timedelta(hours=7))

ALERTS = ("notification.alerts", ("energy.alert.opened",))
OPS = ("notification.ops", ("energy.nilm.lagging", "copilot.feedback.negative"))


async def on_alert(s: AsyncSession, body: dict) -> None:
    # Per day, not per alert: a cause that comes and goes is mailed once a day.
    day = datetime.now(UTC).astimezone(ICT).date()
    await s.execute(
        insert(Notification)
        .values(
            kind="alert",
            channel="email",
            target=f"home:{body['home_id']}",
            ref=f"{body['home_id']}:{body['dedup_key']}:{day}",
            payload=body,
        )
        .on_conflict_do_nothing()
    )


async def on_ops(s: AsyncSession, body: dict) -> None:
    if "home_ids" in body:
        kind, ref, user_id = "nilm_lag", str(body["event_id"]), None
        labels = {"purpose": "nilm_lag", "data": ["home_id"]}
        homes = ", ".join(map(str, body["home_ids"]))
        text_ = f"NILM chậm {body['lag_days']} ngày ở {len(body['home_ids'])} nhà: {homes}"
    else:
        kind, ref = "feedback", str(body["message_id"])
        user_id = body.get("user_id")  # the rater's own log lists what left about them
        labels = {
            "purpose": "feedback",
            "data": body.get("data", ["rating"]),
            "home_id": body.get("home_id"),
        }
        text_ = f"Phản hồi xấu cho tin nhắn {ref}"
        if body.get("share_content"):
            text_ += f"\nHỏi: {body.get('question', '')}\nĐáp: {body.get('answer', '')}"
    await s.execute(
        insert(Notification)
        .values(
            kind=kind,
            channel="telegram",
            target="telegram",
            user_id=user_id,
            ref=ref,
            payload={"text": text_, **labels},
        )
        .on_conflict_do_nothing()
    )
