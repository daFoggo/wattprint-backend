"""Proposals Wappi prepares unasked (Phase 3, plan.md P5): a member's money watch fired, so a new
conversation opens with one card. No model call writes the text (fixed words, nothing to steer),
and nothing runs until the member confirms the card; confirm checks role, consent and args again.
"""

import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.actions import SYSTEM_PROPOSAL_TTL_HOURS
from wattprint_common.events import emit
from wattprint_common.exceptions import AppError

from ..dependencies import ai_detail
from ..models import Conversation, Message
from . import actions, tool_client
from .toolkit import Ctx, Outcome

log = logging.getLogger("copilot.proactive")
MONEY = {"bill_vnd", "forecast_vnd"}
TTL = timedelta(hours=SYSTEM_PROPOSAL_TTL_HOURS)  # a push may be read hours later
PLAN_SIZE = 3

TITLE = "Tiền điện sắp vượt mức bạn đặt"
TEXT = {
    "start_plan": "Tiền điện kỳ này đã vượt mức cảnh báo bạn đặt. Mình đã chuẩn bị một kế hoạch "
    "tiết kiệm từ ba gợi ý tiết kiệm nhiều nhất của nhà bạn. Bạn xem thẻ bên dưới và xác nhận "
    "nếu muốn bắt đầu.",
    "set_notification_preference": "Tiền điện kỳ này đã vượt mức cảnh báo bạn đặt, và kế hoạch "
    "tiết kiệm của bạn đang chạy. Mình có thể báo khi tiền điện sắp lên bậc giá cao hơn. Bạn "
    "xác nhận trên thẻ nếu muốn bật.",
}


def _wanted(body: dict) -> bool:
    p = body.get("payload") or {}
    return (
        body.get("kind") == "watch_hit"
        and p.get("metric") in MONEY
        and p.get("op") == "gt"
        and bool(body.get("watch_owner_id"))
    )


async def _ok(ctx: Ctx, name: str, args: dict[str, Any]) -> dict[str, Any]:
    """A read tool's data; energy away raises, so the event is delivered again later."""
    out, ok, _ = await tool_client.call(ctx, name, args)
    if not ok and out.data.get("error") == tool_client.UNAVAILABLE:
        raise AppError("energy unavailable", code="energy_unavailable")
    return out.data if ok else {}


async def _draft(ctx: Ctx):
    """start_plan from the top advice when no plan runs; else tier alerts when off; else None."""
    if "note" in await _ok(ctx, "plan_progress", {}):  # energy's "no active plan"
        advice = [
            a for d in (await _ok(ctx, "device_forecast", {})).get("devices", [])
            for a in d.get("advice", [])
        ]  # fmt: skip
        advice.sort(key=lambda a: a.get("saves_vnd") or 0, reverse=True)
        if advice:
            ids = [a["id"] for a in advice[:PLAN_SIZE]]
            drafted = await actions.DRAFTS["start_plan"](ctx, {"actions": ids})
            if not isinstance(drafted[0], Outcome):
                return "start_plan", drafted
    args = {"field": "notify_tier", "enabled": True}
    drafted = await actions.DRAFTS[actions.NAME](ctx, args)
    return (None, None) if isinstance(drafted[0], Outcome) else (actions.NAME, drafted)


async def on_alert(s: AsyncSession, body: dict) -> None:
    if not _wanted(body):
        return
    user_id, home_id = uuid.UUID(body["watch_owner_id"]), uuid.UUID(body["home_id"])
    m = await tool_client.membership(user_id, home_id)
    if m is None or m["role"] == "viewer" or not m.get("wappi_consent"):
        return
    ctx = Ctx(
        None,
        home_id,
        datetime.now(UTC),
        "vi",
        user_id=user_id,
        detail=ai_detail(m["detail"]),
        role=m["role"],
    )
    kind, drafted = await _draft(ctx)
    if kind is None:
        return
    args, preview, target, _ = drafted
    provenance = {"source": "system", "alert": str(body["alert_id"]), "after_untrusted_read": False}
    a = actions._proposal(ctx, kind, args, preview, target, provenance)
    a = a.model_copy(update={"expires_at": a.updated_at + TTL})
    conversation = Conversation(home_id=home_id, user_id=user_id, title=TITLE)
    s.add(conversation)
    await s.flush()
    message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=TEXT[kind],
        reply={
            "intent": "plan" if kind == "start_plan" else "chat",
            "tier": "estimated",
            "steps": [],
            "sql": None,
            "text": TEXT[kind],
            "sources": [],
            "widgets": [],
            "followUps": [],
            "sent": {"parties": [], "data": [], "detail": ctx.detail},
        },
    )
    s.add(message)
    await s.flush()
    s.add(actions.row(a, message.id, 0))
    await emit(
        s,
        "copilot.proposal.ready",
        {
            "user_id": user_id,
            "home_id": home_id,
            "conversation_id": conversation.id,
            "action_id": a.id,
            "kind": kind,
        },
    )
    log.info("proposal %s (%s) prepared for alert %s", a.id, kind, body["alert_id"])
