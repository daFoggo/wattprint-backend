"""Phase 1: events become rows, nothing else. No call to another service happens here."""

import uuid
from datetime import UTC, datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Notification
from .templates import plan_line

ICT = timezone(timedelta(hours=7))

ALERTS = ("notification.alerts", ("energy.alert.opened",))
GUEST = ("notification.guest", ("account.guest.expired",))
OPS = ("notification.ops", ("energy.nilm.lagging", "copilot.feedback.negative"))
PLANS = ("notification.plans", ("energy.plan.checkin",))
WAPPI = ("notification.wappi", ("copilot.proposal.ready",))
WAPPI_TITLE = "Wappi có đề xuất cho bạn"
WAPPI_BODY = {
    "start_plan": "Tiền điện kỳ này đã vượt mức bạn đặt. Wappi đã chuẩn bị một kế hoạch tiết "
    "kiệm, bạn xem và xác nhận nhé.",
    "set_notification_preference": "Tiền điện kỳ này đã vượt mức bạn đặt. Wappi gợi ý bật "
    "thông báo bậc giá, bạn xem và xác nhận nhé.",
}
PLAN_TITLE = "Kế hoạch tiết kiệm: nửa chặng"
PLAN_GENERIC = "Kế hoạch tiết kiệm đã qua nửa chặng. Mở WattPrint để xem."


async def forget_user(s: AsyncSession, user_id) -> None:
    """This user's devices, messages, choices and outbound log, in the caller's transaction."""
    for table in ("tb_device_token", "tb_notification", "tb_preference", "tb_outbound_log"):
        await s.execute(text(f"DELETE FROM {table} WHERE user_id = :u"), {"u": user_id})  # noqa: S608
    # A test mail's repeat guard has no user_id: the sender is the head of its key.
    await s.execute(text("DELETE FROM tb_idempotency WHERE key LIKE :k"), {"k": f"{user_id}:%"})


async def on_guest(s: AsyncSession, body: dict) -> None:
    await forget_user(s, uuid.UUID(body["user_id"]))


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


async def on_plan_checkin(s: AsyncSession, body: dict) -> None:
    """One push per plan, kept in the app list even when no device takes it."""
    text_ = plan_line(body["progress"])
    generic = {"title": PLAN_TITLE, "body": PLAN_GENERIC}
    await s.execute(
        insert(Notification)
        .values(
            kind="plan_checkin",
            channel="push",
            target=f"user:{body['user_id']}",
            user_id=uuid.UUID(body["user_id"]),
            ref=body["plan_id"],
            title=PLAN_TITLE,
            body=text_,
            nav_target="plan",
            # home_id: checked again at send time, a member who left the home gets nothing
            payload={**generic, "body": text_, "generic": generic, "home_id": body["home_id"]},
            next_attempt_at=datetime.now(UTC),
        )
        .on_conflict_do_nothing()
    )


async def on_proposal_ready(s: AsyncSession, body: dict) -> None:
    """One push per prepared conversation; ref is the conversation the app opens."""
    text_ = WAPPI_BODY.get(body["kind"], "Wappi đã chuẩn bị một đề xuất, bạn xem và xác nhận nhé.")
    await s.execute(
        insert(Notification)
        .values(
            kind="wappi",
            channel="push",
            target=f"user:{body['user_id']}",
            user_id=uuid.UUID(body["user_id"]),
            ref=body["conversation_id"],
            title=WAPPI_TITLE,
            body=text_,
            nav_target="wappi",
            payload={"title": WAPPI_TITLE, "body": text_, "home_id": body["home_id"]},
            next_attempt_at=datetime.now(UTC),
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
