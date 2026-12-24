"""Wappi's in-app actions (docs/work/2026-12-17-wappi-actions/spec.md): the action tools the model
may see, a write turned into a proposal from a dry run, and confirm, cancel and undo, which never
call the model. The contract is `wattprint_common.actions`.

A proposal is a row of `ai.ai_action` under its answer (docs/work/2026-12-18-wappi-phase3/plan.md
P1): history shows its state and erasing the conversation erases it. An answer stored before that
table keeps its actions in `reply.actions[]` until one of them is used (P3).
"""

import asyncio
import copy
import hashlib
import json
import time
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.actions import (
    CAPABILITY,
    HOURLY_METRICS,
    KINDS,
    PROPOSAL_TTL_MINUTES,
    TARGET_PARAMS,
    Action,
    ActionResult,
    ActionStatus,
    ErrorCode,
    Resource,
    Target,
    UiCommand,
    needs_for,
)
from wattprint_common.exceptions import AppError, ConflictError

from ..database import SessionLocal
from ..dependencies import Member
from ..models import ActionRow, Conversation, Message, ToolCall
from ..utils import ActionNotFoundError
from . import reply, tool_client
from .toolkit import Ctx, Outcome, fn_spec, vi

# An execution older than this is retried with the same key; longer than energy's slowest write
# (tool_client.WRITE_TOTAL_S, a custom watch) so a retry never races a run still going.
STUCK = timedelta(minutes=3)
UNDO_FOR = timedelta(hours=24)  # how long a done action can be undone (research.md 3.5)
# A new plan is withdrawn only right after it starts (research.md 4); later it is stopped.
UNDO_WINDOW = {"start_plan": timedelta(minutes=10)}
# energy's answers when the thing is not there (core tools.py NO_PLAN, alert_feedback)
NO_PLAN = "no active plan: the user can start one (device_forecast, then propose_plan)"
NO_ALERT = "unknown alert_id; call alerts"
UNTRUSTED_READS = {"search_documents", "query_data"}  # text written outside the home
PREFS = {
    "notify_anomaly": ("Thông báo bất thường", "Unusual-usage alerts"),
    "notify_tier": ("Thông báo bậc giá", "Price-tier alerts"),
    "weekly_summary": ("Tổng kết tuần", "Weekly summary"),
}
# A client without actions_v1 gets navigate as a link (D8): the targets its links widget opens.
LINK_OF = {
    "alerts": "alerts",
    "devices": "devices",
    "device": "devices",
    "bill": "bill",
    "bill.forecast": "bill",
    "stats": "statistics",
    "stats.standby": "statistics",
    "stats.peers": "statistics",
    "settings.notifications": "settings",
    "settings.privacy": "settings",
    "settings.home": "settings",
    "settings.account": "settings",
}
# The navigate tool's one `id`, by the param each target names it.
_ID_PARAM = {"alerts": "watch", "device": "id", "plan.record": "id"}

SPECS = {
    "navigate": fn_spec(
        "navigate",
        "Open a page of the app when the user asks to see or go to it. alerts = the alerts "
        "page (id: a watch_id to show); device = one device (id: its id); plan = the savings "
        "plan; settings.notifications = which notifications the user gets.",
        {
            "target": {"type": "string", "enum": [k for k in TARGET_PARAMS if k != "plan.new"]},
            "id": {"type": "string", "description": "only for alerts, device, plan.record"},
        },
        ["target"],
    ),
    "set_theme": fn_spec(
        "set_theme",
        "Switch the app's look when the user asks: light, dark, or system (follow the phone).",
        {"value": {"type": "string", "enum": ["light", "dark", "system"]}},
        ["value"],
    ),
    "set_language": fn_spec(
        "set_language",
        "Switch the app's language when the user asks: vi or en.",
        {"value": {"type": "string", "enum": ["vi", "en"]}},
        ["value"],
    ),
    "set_notification_preference": fn_spec(
        "set_notification_preference",
        "Turn one of the user's notifications on or off when they ask. notify_anomaly = "
        "unusual-usage alerts, notify_tier = when the bill reaches a higher price tier, "
        "weekly_summary = the weekly summary. The user confirms it on a card.",
        {"field": {"type": "string", "enum": list(PREFS)}, "enabled": {"type": "boolean"}},
        ["field", "enabled"],
    ),
}
LINK_SPEC = fn_spec(
    "navigate",
    "Give the user a link to a page of the app when they ask to see it, or when they ask for a "
    "change you cannot make here (alerts = set or cancel an alert; settings.notifications = "
    "which notifications they get). Then tell them what to do on that page.",
    {"target": {"type": "string", "enum": list(LINK_OF)}},
    ["target"],
)


def _name(spec: dict) -> str:
    return spec["function"]["name"]


def offered(specs: list[dict], role: str | None, detail: str, capabilities) -> list[dict]:
    """The tools the model sees (D8). A client without actions_v1 gets no action tool, only
    navigate as a link; a demo viewer no write to the home; daily detail no hourly metric."""
    if CAPABILITY not in capabilities:
        return [s for s in specs if _name(s) not in KINDS] + [LINK_SPEC]
    out = []
    for spec in [*specs, *SPECS.values()]:
        kind = KINDS.get(_name(spec))
        if kind and "writable" in kind.needs and role == "viewer":
            continue
        if _name(spec) == "create_watch" and detail != "hourly":
            spec = copy.deepcopy(spec)
            metric = spec["function"]["parameters"]["properties"]["metric"]
            metric["enum"] = [m for m in metric["enum"] if m not in HOURLY_METRICS]
        out.append(spec)
    return out


class Pending:
    """What one answer proposed (at most one write, D7) and the client commands it sent."""

    def __init__(self, links_only: bool = False) -> None:
        self.links_only = links_only  # an old client: navigate becomes a link, nothing else runs
        self.actions: list[Action] = []
        self.commands: list[UiCommand] = []

    def dump(self) -> dict[str, Any]:
        """The reply's fields; `auto` only for a lone navigate (research.md 3.5)."""
        if len(self.commands) == 1 and self.commands[0].kind == "navigate":
            self.commands[0].auto = True
        out: dict[str, Any] = {}
        if self.actions:
            out["actions"] = [a.model_dump(mode="json") for a in self.actions]
        if self.commands:
            out["ui_commands"] = [c.model_dump(mode="json") for c in self.commands]
        return out


def _hash(args: dict[str, Any]) -> str:
    canon = json.dumps(args, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode()).hexdigest()


def _error(message: str, name: str) -> tuple[Outcome, bool, int]:
    return Outcome({"error": message}, name), False, 0


def _num(value: float | None, lang: str) -> str:
    if value is None:
        return ""
    text = f"{value:,.2f}".rstrip("0").rstrip(".")
    return text.replace(",", "_").replace(".", ",").replace("_", ".") if lang == "vi" else text


def _amount(value: float | None, unit: str, lang: str) -> str:
    if unit.lower() == "vnd":
        return f"{_num(value, lang)} đ" if lang == "vi" else f"{_num(value, lang)} VND"
    return f"{_num(value, lang)} {unit}".strip()


def _condition(text: str | None, lang: str) -> str | None:
    """Energy's "> 1000000.0 vnd" as the card says it: "> 1.000.000 đ"."""
    sign, _, rest = (text or "").partition(" ")
    number, _, unit = rest.partition(" ")
    try:
        return f"{sign} {_amount(float(number), unit, lang)}"
    except ValueError:
        return text


async def handle(
    ctx: Ctx, name: str, args: dict[str, Any], pending: Pending, read_outside: bool
) -> tuple[Outcome, bool, int]:
    """An action tool call: a client command, or a write turned into a proposal. Nothing is
    written here; the outcome tells the model what the user will see."""
    if KINDS[name].locus == "client":
        return _command(ctx, name, args, pending)
    if pending.actions:
        return _error(
            "one change per answer: the user confirms the card first; offer the rest as a "
            "next step",
            name,
        )
    if "writable" in needs_for(name, args) and ctx.role == "viewer":
        return _error("this is a read-only demo home: say changes cannot be made here", name)
    if "hourly" in needs_for(name, args) and ctx.detail != "hourly":
        return _error(
            "needs_hourly: the owner set Wappi to daily detail; this alert needs hourly data "
            "(Settings > Privacy)",
            name,
        )
    drafted = await DRAFTS[name](ctx, args)
    if isinstance(drafted[0], Outcome):
        return drafted  # the dry run's refusal, for the model to explain
    proposal_args, preview, target, told = drafted
    provenance = {"source": "chat", "after_untrusted_read": read_outside}
    pending.actions.append(_proposal(ctx, name, proposal_args, preview, target, provenance))
    note = (
        "Not done yet: the app shows the user a card to confirm. Say in one sentence what will "
        "change and ask them to confirm on the card; never say it is done."
    )
    told = {"proposed": True, "note": note, **told}
    return Outcome(told, preview["title"], sql=proposal_args.get("sql")), True, 0


def _proposal(
    ctx: Ctx,
    name: str,
    args: dict[str, Any],
    preview: dict[str, Any],
    target: Target,
    provenance: dict[str, Any],
) -> Action:
    now = datetime.now(UTC)
    return Action(
        id=uuid.uuid7(),
        kind=name,
        tier=KINDS[name].tier,
        args=args,
        args_hash=_hash(args),
        preview=preview,
        expires_at=now + timedelta(minutes=PROPOSAL_TTL_MINUTES),
        updated_at=now,
        target=target,
        provenance={
            **provenance,
            "question": ctx.question[:400],  # stored as the watch's utterance on confirm
            "lang": ctx.lang,  # the card's language: the result message speaks it too
        },
    )


def _command(ctx: Ctx, name: str, args: dict[str, Any], pending: Pending):
    if pending.links_only:
        link = LINK_OF.get(args.get("target"))
        if name != "navigate" or link is None:
            return _error("this app cannot open that: name the page in words", name)
        return Outcome({"linked": True, "note": "a link to the page is under your answer"},
                       name, links=[link]), True, 0  # fmt: skip
    try:
        if name == "navigate":
            key = args.get("target")
            params = {}
            if args.get("id") and _ID_PARAM.get(key) in TARGET_PARAMS.get(key, ()):
                params[_ID_PARAM[key]] = args["id"]
            command = UiCommand(id=uuid.uuid7(), kind=name, target=Target(key=key, params=params))
        else:
            command = UiCommand(id=uuid.uuid7(), kind=name, value=args.get("value"))
    except ValidationError as e:
        return _error(f"invalid call: {e.errors()[0]['msg']}", name)
    pending.commands.append(command)
    told = {"sent": True, "note": "the app does it after your answer; the user can undo it"}
    return Outcome(told, name), True, 0


# ---- drafts: a dry run and the card's content, or the refusal ----


async def _draft_create_watch(ctx: Ctx, args: dict[str, Any]):
    out, ok, ms = await tool_client.call(ctx, "create_watch", args, dry_run=True)
    if not ok:
        return out, ok, ms
    d, widget = out.data, out.widgets[0] if out.widgets else None
    label = d.get("label") or args.get("label", "")
    if args.get("metric") in ("device_on", "device_off"):
        on = args["metric"] == "device_on"
        verb = vi(ctx, "bật", "on") if on else vi(ctx, "tắt", "off")
        condition = vi(ctx, f"mỗi lần {verb}", f"each time it turns {verb}")
    elif widget is not None:
        sign = ">" if widget.op == "gt" else "<"
        condition = f"{sign} {_amount(widget.threshold, widget.unit, ctx.lang)}"
    else:
        condition = d.get("condition", "")
    unit = widget.unit if widget is not None else ""
    preview = {
        "title": vi(ctx, "Đặt cảnh báo", "Set an alert"),
        "label": label,
        "device": d.get("device"),  # energy's own name for it, when it sends one
        "before": None,
        "after": f"{label} {condition}".strip(),
        "value_now": d.get("value_now"),
        "value_now_text": _amount(d.get("value_now"), unit, ctx.lang)
        if d.get("value_now") is not None
        else None,
        "last_day": d.get("last_day"),
        "repeat": d.get("repeat", args.get("repeat", True)),  # energy's row; older energy omits it
    }
    stored = dict(args)
    if args.get("metric") == "custom" and out.sql:
        stored["sql"] = out.sql  # D13: confirm reuses it, text2sql is not asked again
    told = {k: d.get(k) for k in ("label", "condition", "value_now", "last_day")}
    return stored, preview, Target(key="alerts"), told


async def _draft_cancel_watch(ctx: Ctx, args: dict[str, Any]):
    out, ok, ms = await tool_client.call(ctx, "cancel_watch", args, dry_run=True)
    if not ok:
        return out, ok, ms
    d = out.data
    preview = {
        "title": vi(ctx, "Huỷ cảnh báo", "Cancel an alert"),
        "label": d.get("label"),  # the stored row's, not the model's words
        "device": d.get("device"),
        "condition": _condition(d.get("condition"), ctx.lang),
        "before": vi(ctx, "Đang theo dõi", "Watching"),
        "after": vi(ctx, "Đã huỷ", "Cancelled"),
    }
    watch_id = d["watch_id"]
    told = {"label": d.get("label"), "condition": d.get("condition")}
    return {"watch_id": watch_id}, preview, Target(key="alerts", params={"watch": watch_id}), told


NAME = "set_notification_preference"


async def _draft_preference(ctx: Ctx, args: dict[str, Any]):
    field, enabled = args.get("field"), args.get("enabled")
    if field not in PREFS or not isinstance(enabled, bool) or set(args) - {"field", "enabled"}:
        return _error("invalid call: a field of the three and enabled true or false", NAME)
    try:
        now = (await tool_client.patch_preferences(ctx.user_id, {}))["preferences"]  # a read
    except AppError:
        return _error(tool_client.UNAVAILABLE, NAME)
    if now.get(field) == enabled:
        return _error(f"already {'on' if enabled else 'off'}: tell the user nothing changes", NAME)
    on, off = vi(ctx, "Bật", "On"), vi(ctx, "Tắt", "Off")
    preview = {
        "title": PREFS[field][0 if ctx.lang == "vi" else 1],
        "field": field,
        "before": on if now.get(field) else off,
        "after": on if enabled else off,
    }
    told = {"field": field, "now": now.get(field), "will_be": enabled}
    return dict(args), preview, Target(key="settings.notifications"), told


def _day(iso: str, lang: str) -> str:
    d = datetime.fromisoformat(iso)
    return f"{d.day}/{d.month}" if lang == "vi" else f"{d:%b} {d.day}"


FINAL = ("Không hoàn tác được.", "This cannot be undone.")


async def _draft_start_plan(ctx: Ctx, args: dict[str, Any]):
    ids = args.get("actions")
    if (
        not isinstance(ids, list)
        or not all(isinstance(i, str) for i in ids)
        or set(args) - {"actions"}
    ):
        return _error("invalid call: actions is a list of advice ids", "start_plan")
    ids = list(dict.fromkeys(ids))
    out, ok, ms = await tool_client.call(ctx, "start_plan", {"actions": ids}, dry_run=True)
    if not ok:
        return out, ok, ms
    d = out.data
    kwh, vnd = _num(d["target_kwh"], ctx.lang), _amount(d["target_vnd"], "vnd", ctx.lang)
    end = _day(d["end_on"], ctx.lang)
    preview = {
        "title": vi(ctx, "Bắt đầu kế hoạch tiết kiệm", "Start a savings plan"),
        "actions": d.get("actions", []),
        "before": None,
        "after": vi(
            ctx,
            f"Đến {end}, tiết kiệm khoảng {kwh} kWh ≈ {vnd}",
            f"Until {end}, save about {kwh} kWh ≈ {vnd}",
        ),
        "end_on": d["end_on"],
        "target_kwh": d["target_kwh"],
        "target_vnd": d["target_vnd"],
    }
    told = {k: d[k] for k in ("end_on", "target_kwh", "target_vnd")}
    return {"actions": ids}, preview, Target(key="plan"), told


async def _draft_stop_plan(ctx: Ctx, args: dict[str, Any]):
    # The model names no plan: the card stops the one running now, and only that one.
    out, ok, ms = await tool_client.call(ctx, "stop_plan", {}, dry_run=True)
    if not ok:
        return out, ok, ms
    d = out.data
    end = _day(d["end_on"], ctx.lang)
    preview = {
        "title": vi(ctx, "Dừng kế hoạch tiết kiệm", "Stop the savings plan"),
        "before": vi(ctx, f"Đang chạy đến {end}", f"Running until {end}"),
        "after": vi(ctx, "Đã dừng", "Stopped"),
        "note": vi(ctx, *FINAL),
        "days_measured": d.get("days_measured"),
    }
    told = {"end_on": d["end_on"], "days_measured": d.get("days_measured")}
    plan_id = d["plan_id"]
    return {"plan_id": plan_id}, preview, Target(key="plan.record", params={"id": plan_id}), told


async def _draft_alert_feedback(ctx: Ctx, args: dict[str, Any]):
    alert_id = args.get("alert_id")
    if not isinstance(alert_id, str) or set(args) - {"alert_id"}:
        return _error("invalid call: alert_id from alerts", "alert_feedback")
    out, ok, ms = await tool_client.call(
        ctx, "alert_feedback", {"alert_id": alert_id}, dry_run=True
    )
    if not ok:
        return out, ok, ms
    preview = {
        "title": vi(ctx, "Cảnh báo này không phải bất thường", "This alert was not a problem"),
        "kind": out.data.get("kind"),
        "before": None,
        "after": vi(
            ctx,
            "Wappi sẽ bớt nhạy với loại cảnh báo này cho cả nhà",
            "Alerts of this kind become less sensitive for the whole home",
        ),
        "note": vi(ctx, *FINAL),
    }
    told = {"kind": out.data.get("kind"), "for": "the whole home"}
    return {"alert_id": alert_id}, preview, Target(key="alerts"), told


DRAFTS = {
    "create_watch": _draft_create_watch,
    "cancel_watch": _draft_cancel_watch,
    "set_notification_preference": _draft_preference,
    "start_plan": _draft_start_plan,
    "stop_plan": _draft_stop_plan,
    "alert_feedback": _draft_alert_feedback,
}

# ---- confirm, cancel, undo ----

RESOURCES = {
    "create_watch": [Resource.watches],
    "cancel_watch": [Resource.watches],
    "set_notification_preference": [Resource.notification_prefs],
    "start_plan": [Resource.plan],
    "stop_plan": [Resource.plan],
    "alert_feedback": [Resource.alerts],
}
GONE = "unknown watch_id; call list_watches"  # energy's answer for an alert that is not there
# energy's refusals (core create_watch/cancel_watch) as the contract's codes
_CODES = {
    "already_crossed": ErrorCode.already_crossed,
    "too_many": ErrorCode.too_many,
    "duplicate_watch": ErrorCode.duplicate,
    "needs_hourly": ErrorCode.needs_hourly,
    GONE: ErrorCode.not_found,
    "plan_exists": ErrorCode.plan_exists,
    NO_PLAN: ErrorCode.not_found,
    NO_ALERT: ErrorCode.not_found,
}
MESSAGES = {
    ("create_watch", "succeeded"): ("Đã đặt cảnh báo: {after}.", "Alert set: {after}."),
    ("create_watch", "undone"): ("Đã huỷ cảnh báo vừa đặt.", "The new alert is cancelled."),
    ("cancel_watch", "succeeded"): ("Đã huỷ cảnh báo {label}.", "Alert {label} cancelled."),
    ("set_notification_preference", "succeeded"): ("{title}: {after}.", "{title}: {after}."),
    ("set_notification_preference", "undone"): ("{title}: {before}.", "{title}: {before}."),
    ("start_plan", "succeeded"): ("Đã bắt đầu kế hoạch. {after}.", "Plan started. {after}."),
    ("start_plan", "undone"): ("Đã huỷ kế hoạch vừa bắt đầu.", "The new plan is withdrawn."),
    ("stop_plan", "succeeded"): ("Đã dừng kế hoạch tiết kiệm.", "The savings plan is stopped."),
    ("alert_feedback", "succeeded"): (
        "Đã ghi nhận. Wappi sẽ bớt nhạy với loại cảnh báo này.",
        "Noted. Alerts of this kind become less sensitive.",
    ),
    "cancelled": ("Đã bỏ qua đề xuất.", "Proposal dismissed."),
    "expired": ("Đề xuất đã hết hạn, hãy hỏi lại Wappi.", "Expired; ask Wappi again."),
    "failed": ("Chưa làm được việc này.", "This could not be done."),
    "executing": ("Đang thực hiện, thử lại sau giây lát.", "Still running; try again shortly."),
}
FAILED = {
    ErrorCode.upstream: (
        "Chưa kết nối được, hãy bấm xác nhận lại.",
        "Could not reach the service; confirm again.",
    ),
    ErrorCode.forbidden: ("Bạn không còn quyền làm việc này.", "You may no longer do this."),
    ErrorCode.needs_hourly: (
        "Cần mức chi tiết theo giờ (Cài đặt > Quyền riêng tư).",
        "Needs hourly detail (Settings > Privacy).",
    ),
    ErrorCode.already_crossed: ("Con số đã vượt ngưỡng này rồi.", "The value is already past it."),
    ErrorCode.duplicate: ("Cảnh báo này đã có.", "This alert already exists."),
    ErrorCode.too_many: ("Đã đủ số cảnh báo tối đa.", "You have the most alerts allowed."),
    ErrorCode.not_found: ("Không còn cảnh báo này.", "This alert no longer exists."),
    ErrorCode.plan_exists: ("Bạn đang có một kế hoạch chạy.", "A plan is already running."),
    ("start_plan", ErrorCode.too_many): (
        "Một kế hoạch có tối đa 3 việc.",
        "A plan has 3 actions at most.",
    ),
    ("stop_plan", ErrorCode.not_found): ("Không có kế hoạch nào đang chạy.", "No plan is running."),
}


def _lang(a: Action) -> str:
    return (a.provenance or {}).get("lang", "vi")


def _message(a: Action) -> str:
    i = 0 if _lang(a) == "vi" else 1
    failed = FAILED.get((a.kind, a.error)) or FAILED.get(a.error)
    if a.status in (ActionStatus.failed, ActionStatus.proposed) and failed:
        return failed[i]
    template = MESSAGES.get((a.kind, a.status.value)) or MESSAGES.get(a.status.value)
    return template[i].format(**{k: v or "" for k, v in a.preview.items()}) if template else ""


async def _follow_up(s: AsyncSession, a: Action, lock: bool = False) -> Action | None:
    """The proposal this action's result offered (a budget after a plan), as stored."""
    follow = (a.result or {}).get("follow_up")
    r = follow and await s.get(
        ActionRow, uuid.UUID(follow), with_for_update=lock, populate_existing=True
    )
    return Action.model_validate(r.body) if r else None


def _result(a: Action, follow: Action | None = None) -> ActionResult:
    """`follow`: the follow-up proposal, read before a commit or rollback expires the rows."""
    done = a.status in (ActionStatus.succeeded, ActionStatus.undone)
    return ActionResult(
        id=a.id,
        status=a.status,
        result=a.result,
        undo=a.undo if a.status == ActionStatus.succeeded else None,
        target=a.target,
        resources=RESOURCES[a.kind] if done else [],
        message=_message(a),
        error=a.error,
        follow_up=follow if a.status == ActionStatus.succeeded else None,
    )


def row(a: Action, message_id: uuid.UUID, ord_: int) -> ActionRow:
    """A new action's row under its answer."""
    body = a.model_dump(mode="json")
    return ActionRow(
        id=a.id, message_id=message_id, ord=ord_, kind=a.kind, status=body["status"], body=body
    )


def _owned(member: Member):
    """The caller's own conversations in this home."""
    return (
        Conversation.user_id == member.user_id,
        Conversation.home_id == member.home_id,
        Message.role == "assistant",
    )


async def _adopt(s: AsyncSession, member: Member, action_id: uuid.UUID) -> bool:
    """An answer stored before ai_action (P3): all its actions move into the table now."""
    m = await s.scalar(
        select(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(*_owned(member), Message.reply.contains({"actions": [{"id": str(action_id)}]}))
        # NO KEY UPDATE: recording a tool call under this answer (a foreign key) must not wait
        .with_for_update(of=Message, key_share=True)
    )
    if m is None:
        return False
    s.add_all(
        ActionRow(
            id=uuid.UUID(x["id"]),
            message_id=m.id,
            ord=i,
            kind=x["kind"],
            status=x["status"],
            body=x,
        )  # fmt: skip
        for i, x in enumerate(m.reply["actions"])
    )
    m.reply = {k: v for k, v in m.reply.items() if k != "actions"}
    await s.flush()
    return True


async def _locked(
    s: AsyncSession, member: Member, action_id: uuid.UUID, lock: bool = True
) -> tuple[ActionRow, Action]:
    """The action's row (locked unless `lock` is off), only within the caller's own
    conversations."""
    q = (
        select(ActionRow)
        .join(Message, Message.id == ActionRow.message_id)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(ActionRow.id == action_id, *_owned(member))
        .execution_options(populate_existing=True)
    )
    if lock:
        q = q.with_for_update(of=ActionRow)
    r = await s.scalar(q)
    if r is None:
        # moved now, or by a second tap that held the answer while this one waited for it
        await _adopt(s, member, action_id)
        r = await s.scalar(q)
    if r is None:
        raise ActionNotFoundError
    return r, Action.model_validate(r.body)


async def _save(s: AsyncSession, *changed: Action) -> None:
    """Store the changed actions (their rows are in this session, locked) and commit."""
    for a in changed:
        a.updated_at = datetime.now(UTC)
        r = await s.get(ActionRow, a.id)
        r.status, r.body = a.status.value, a.model_dump(mode="json")
    await s.commit()


async def _add(s: AsyncSession, message_id: uuid.UUID, a: Action) -> None:
    """A new action under an answer that has some already (a follow-up)."""
    last = await s.scalar(select(func.max(ActionRow.ord)).where(ActionRow.message_id == message_id))
    s.add(row(a, message_id, (last or 0) + 1))


def _forbidden(member: Member, a: Action) -> ErrorCode | None:
    """Re-checked at confirm and undo: the role or the detail level may have changed."""
    needs = needs_for(a.kind, a.args)
    if member.role == "viewer" and "writable" in needs:
        return ErrorCode.forbidden
    if "hourly" in needs and member.detail != "hourly":
        return ErrorCode.needs_hourly
    return None


def _ctx(member: Member, a: Action) -> Ctx:
    return Ctx(
        None,
        member.home_id,
        datetime.now(UTC),
        _lang(a),
        user_id=member.user_id,
        question=(a.provenance or {}).get("question", ""),
        read_only=member.role == "viewer",
        detail=member.detail,
        role=member.role,
    )


async def _run(
    member: Member, a: Action, *, undo: bool = False
) -> tuple[dict[str, Any], str | None]:
    """Execute the action (or its undo) through the internal path: (result, error); on an
    error the result keeps what energy said (value_now for already_crossed)."""
    ctx = _ctx(member, a)
    key = f"action:{a.id}:undo" if undo else f"action:{a.id}"
    if a.kind == "set_notification_preference":
        field = a.args["field"]
        # A switch is proposed only when it differs, so undo is the opposite of what was set.
        value = not a.args["enabled"] if undo else a.args["enabled"]
        try:
            changed = await tool_client.patch_preferences(member.user_id, {field: value})
        except AppError:
            return {}, tool_client.UNAVAILABLE
        return {"field": field, "value": value, "previous": changed["previous"][field]}, None
    discard = False
    if a.kind == "create_watch" and undo:
        name, args, sql = "cancel_watch", {"watch_id": a.result["watch_id"]}, None
    elif a.kind == "start_plan" and undo:
        name, args, sql = "stop_plan", {"plan_id": a.result["plan_id"]}, None
        discard = True  # no frozen day yet: removed, not kept as an empty stopped plan
    else:
        name, args = a.kind, dict(a.args)
        sql = args.pop("sql", None)
    out, ok, _ = await tool_client.call(ctx, name, args, key, sql=sql, discard=discard)
    d = out.data if isinstance(out.data, dict) else {}
    if not ok:
        return {"error": str(d.get("error")), "value_now": d.get("value_now")}, str(d.get("error"))
    keep = (
        *("watch_id", "label", "condition", "value_now", "last_day"),
        *("plan_id", "end_on", "target_kwh", "target_vnd", "budget_vnd", "discarded"),
        *("alert_id", "kind"),
    )
    result = {k: d[k] for k in keep if k in d}
    if out.widgets:
        result["widget"] = out.widgets[0].model_dump(mode="json")
    return result, None


def _record(
    s: AsyncSession, r: ActionRow, name: str, args: dict, ok: bool, sql: str | None
) -> None:
    s.add(
        ToolCall(message_id=r.message_id, tool=name, input=args, sql_text=sql, ok=ok, duration_ms=0)
    )


async def confirm(s: AsyncSession, member: Member, action_id: uuid.UUID) -> ActionResult:
    """Execute a proposal once (D6): the model is not called and the key is action:<id>."""
    r, a = await _locked(s, member, action_id)
    now = datetime.now(UTC)
    if a.status == ActionStatus.succeeded:
        out = _result(a, await _follow_up(s, a))  # a double tap or a retry: the same answer
        await s.rollback()
        return out
    if a.status == ActionStatus.executing and now - (a.updated_at or now) < STUCK:
        await s.rollback()
        raise ConflictError("This action is still running", code="action_running")
    if a.status not in (ActionStatus.proposed, ActionStatus.executing):
        await s.rollback()
        raise ConflictError("This action can no longer be confirmed", code="action_conflict")
    # An attempt that did not reach energy may still have run there: retried, never expired.
    if a.status == ActionStatus.proposed and now >= a.expires_at and a.error != ErrorCode.upstream:
        a.status, a.error = ActionStatus.expired, ErrorCode.expired
        await _save(s, a)
        return _result(a)
    why = ErrorCode.invalid_args if _hash(a.args) != a.args_hash else _forbidden(member, a)
    if why:
        a.status, a.error = ActionStatus.failed, why
        await _save(s, a)
        return _result(a)
    a.status, a.error = ActionStatus.executing, None
    await _save(s, a)  # unlocked while energy works (a custom watch can take 2 minutes)

    result, error = await _run(member, a)

    if error == tool_client.BUSY:  # an earlier run still holds the key: it will finish this
        raise ConflictError("This action is still running", code="action_running")
    r, a = await _locked(s, member, action_id)
    if a.status != ActionStatus.executing:  # a stale retry finished it meanwhile
        out = _result(a, await _follow_up(s, a))
        await s.rollback()
        return out
    if error == tool_client.UNAVAILABLE:
        # Not known to have run: back to proposed; a new confirm reuses the same key.
        a.status, a.error = ActionStatus.proposed, ErrorCode.upstream
        await _save(s, a)
        return _result(a)
    if error:
        a.status, a.error = ActionStatus.failed, _CODES.get(error, ErrorCode.invalid_args)
        a.result = result
    else:
        a.status, a.result = ActionStatus.succeeded, result
        if a.kind == "create_watch":
            a.target = Target(key="alerts", params={"watch": result["watch_id"]})
        if a.kind == "start_plan":
            a.target = Target(key="plan.record", params={"id": result["plan_id"]})
        if KINDS[a.kind].undoable:
            a.undo = {"until": (now + UNDO_WINDOW.get(a.kind, UNDO_FOR)).isoformat()}
    _record(s, r, a.kind, a.args, error is None, a.args.get("sql"))  # each call keeps its SQL
    await _save(s, a)
    follow = None
    if a.kind == "start_plan" and a.status == ActionStatus.succeeded:
        follow = await _budget(member, a)  # a dry run: no row held while energy answers
        if follow is not None:
            r, a = await _locked(s, member, action_id)
            if a.status != ActionStatus.succeeded:  # undone meanwhile: no budget to offer
                await s.rollback()
                return _result(a)
            await _add(s, r.message_id, follow)
            a.result = {**(a.result or {}), "follow_up": str(follow.id)}
            await _save(s, a)
    return _result(a, follow)


async def _budget(member: Member, a: Action) -> Action | None:
    """After a plan starts, a NEW proposal (research.md 4): tell me when this cycle's bill passes
    what it would be if the plan saves what it aims to. The running bill, not the forecast: the
    forecast does not know the plan yet, so it starts above this line and would alert at once."""
    budget, end = a.result.get("budget_vnd"), a.result.get("end_on")
    if not budget or budget <= 0:
        return None
    ctx = _ctx(member, a)
    args = {
        "metric": "bill_vnd",
        "op": "gt",
        "threshold": budget,
        "label": vi(ctx, "Tiền điện kỳ này", "This cycle's bill"),
        "ends_on": end,
    }
    drafted = await _draft_create_watch(ctx, args)
    if isinstance(drafted[0], Outcome):
        return None  # an equal alert exists, or energy is away: no offer, the plan stands
    stored, preview, target, _ = drafted
    preview["title"] = vi(ctx, "Đặt ngân sách", "Set a budget")
    provenance = {"source": "follow_up", "after": str(a.id), "after_untrusted_read": False}
    return _proposal(ctx, "create_watch", stored, preview, target, provenance)


async def cancel(s: AsyncSession, member: Member, action_id: uuid.UUID) -> ActionResult:
    _, a = await _locked(s, member, action_id)
    if a.status == ActionStatus.cancelled:
        await s.rollback()
        return _result(a)
    # An attempt that did not reach energy may have run: confirm again to settle it first.
    if a.status != ActionStatus.proposed or a.error == ErrorCode.upstream:
        await s.rollback()
        raise ConflictError("Only a proposal can be dismissed", code="action_conflict")
    a.status = ActionStatus.cancelled
    await _save(s, a)
    return _result(a)


async def undo(s: AsyncSession, member: Member, action_id: uuid.UUID) -> ActionResult:
    """Reverse a done action within its window, holding the row: the undo calls are short."""
    r, a = await _locked(s, member, action_id)
    if a.status == ActionStatus.undone:
        await s.rollback()
        return _result(a)
    if a.status != ActionStatus.succeeded or not a.undo:
        await s.rollback()
        raise ConflictError("This action cannot be undone", code="action_conflict")
    if datetime.now(UTC) > datetime.fromisoformat(a.undo["until"]):
        await s.rollback()
        raise ConflictError("Too late to undo this action", code="undo_expired")
    if _forbidden(member, a):
        await s.rollback()
        raise ConflictError("You may no longer change this", code="action_forbidden")
    result, error = await _run(member, a, undo=True)
    if error and error not in (GONE, NO_PLAN):  # removed or stopped already: undone too
        await s.rollback()
        raise ConflictError("The undo did not go through; try again", code="undo_failed")
    a.status = ActionStatus.undone
    a.result = {**(a.result or {}), "undo": result}
    follow = await _follow_up(s, a, lock=True)
    if follow is not None and follow.status == ActionStatus.proposed:
        follow.status = ActionStatus.cancelled  # a budget for a plan that is gone
    else:
        follow = None
    _record(s, r, f"{a.kind}:undo", a.args, True, None)  # the undo runs no query
    await _save(s, a, *([follow] if follow is not None else []))
    return _result(a)


# ---- the result of a running action, streamed (plan.md P7) ----

# shortcut: one read a second per open stream, no LISTEN/NOTIFY; enough for a few clients at once,
# move to NOTIFY on ai_action if many streams stay open.
WAIT_EVERY_S = 1.0
WAIT_FOR = STUCK  # an execution longer than this is retried by the next confirm anyway
KEEP_ALIVE_S = 15.0  # a comment line, so the gateway's idle timeout (60 s) never cuts the wait


async def current(s: AsyncSession, member: Member, action_id: uuid.UUID) -> ActionResult:
    """The action's result as confirm would answer it now (404 when not the caller's)."""
    _, a = await _locked(s, member, action_id, lock=False)
    out = _result(a, await _follow_up(s, a))
    await s.commit()  # an older answer's actions may have just moved into the table
    return out


async def result_events(
    member: Member, action_id: uuid.UUID, first: ActionResult
) -> AsyncIterator[str]:
    """`action_result` once the action is no longer executing, or its state after WAIT_FOR."""
    out, deadline = first, time.monotonic() + WAIT_FOR.total_seconds()
    said = time.monotonic()
    while out.status == ActionStatus.executing and time.monotonic() < deadline:
        await asyncio.sleep(WAIT_EVERY_S)
        if time.monotonic() - said >= KEEP_ALIVE_S:
            said = time.monotonic()
            yield ": waiting\n\n"
        try:
            async with SessionLocal() as s:
                out = await current(s, member, action_id)
        except ActionNotFoundError:
            break  # its chat was deleted meanwhile: the last state seen, not a cut stream
    data = json.dumps(out.model_dump(mode="json"), ensure_ascii=False)
    yield f"event: action_result\ndata: {data}\n\n"


# ---- a spoken reply to the card (T5b, spec D4b) ----


async def classify(
    s: AsyncSession, member: Member, action_id: uuid.UUID, transcript: str, locale: str
) -> reply.Verdict:
    """What a spoken reply means for this pending card. Never runs it: a `confirm` only tells the
    client it may call confirm, and only for an action that can be undone (D3)."""
    r, a = await _locked(s, member, action_id, lock=False)
    message_id = r.message_id  # read before the commit expires the row
    if a.status != ActionStatus.proposed or a.expires_at <= datetime.now(UTC):
        raise ConflictError(
            "This action is no longer waiting for an answer", code="action_conflict"
        )
    await s.commit()  # no transaction, and so no pooled connection, while the model thinks
    verdict, usage = await reply.judge(a.preview, transcript, locale, KINDS[a.kind].undoable)
    if usage is not None:
        # re-read under a row lock: two replies to one card both count
        m = await s.get(Message, message_id, with_for_update=True, populate_existing=True)
        spent = (m.usage or {}).get("voice_reply") or dict.fromkeys(
            ("calls", "prompt", "completion", "cost"), 0
        )
        m.usage = {
            **(m.usage or {}),
            "voice_reply": {
                "calls": spent["calls"] + 1,
                "prompt": spent["prompt"] + (usage.get("prompt_tokens") or 0),
                "completion": spent["completion"] + (usage.get("completion_tokens") or 0),
                "cost": spent["cost"] + (usage.get("cost") or 0),
            },
        }
        await s.commit()
    return verdict
