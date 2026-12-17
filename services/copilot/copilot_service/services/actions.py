"""Wappi's in-app actions (docs/work/2026-12-17-wappi-actions/spec.md): the action tools the model
may see, a write turned into a proposal from a dry run, and confirm, cancel and undo, which never
call the model. The contract is `wattprint_common.actions`.

A proposal lives in its answer's `reply.actions[]`: history shows its state and erasing the
conversation erases it.
"""

import copy
import hashlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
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

from ..dependencies import Member
from ..models import Conversation, Message, ToolCall
from ..utils import ActionNotFoundError
from . import reply, tool_client
from .toolkit import Ctx, Outcome, fn_spec, vi

# An execution older than this is retried with the same key; longer than energy's slowest write
# (tool_client.WRITE_TOTAL_S, a custom watch) so a retry never races a run still going.
STUCK = timedelta(minutes=3)
UNDO_FOR = timedelta(hours=24)  # how long a done action can be undone (research.md 3.5)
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
    now = datetime.now(UTC)
    action = Action(
        id=uuid.uuid7(),
        kind=name,
        tier=KINDS[name].tier,
        args=proposal_args,
        args_hash=_hash(proposal_args),
        preview=preview,
        expires_at=now + timedelta(minutes=PROPOSAL_TTL_MINUTES),
        updated_at=now,
        target=target,
        provenance={
            "source": "chat",
            "after_untrusted_read": read_outside,
            "question": ctx.question[:400],  # stored as the watch's utterance on confirm
            "lang": ctx.lang,  # the card's language: the result message speaks it too
        },
    )
    pending.actions.append(action)
    note = (
        "Not done yet: the app shows the user a card to confirm. Say in one sentence what will "
        "change and ask them to confirm on the card; never say it is done."
    )
    told = {"proposed": True, "note": note, **told}
    return Outcome(told, preview["title"], sql=proposal_args.get("sql")), True, 0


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


DRAFTS = {
    "create_watch": _draft_create_watch,
    "cancel_watch": _draft_cancel_watch,
    "set_notification_preference": _draft_preference,
}

# ---- confirm, cancel, undo ----

RESOURCES = {
    "create_watch": [Resource.watches],
    "cancel_watch": [Resource.watches],
    "set_notification_preference": [Resource.notification_prefs],
}
GONE = "unknown watch_id; call list_watches"  # energy's answer for an alert that is not there
# energy's refusals (core create_watch/cancel_watch) as the contract's codes
_CODES = {
    "already_crossed": ErrorCode.already_crossed,
    "too_many": ErrorCode.too_many,
    "duplicate_watch": ErrorCode.duplicate,
    "needs_hourly": ErrorCode.needs_hourly,
    GONE: ErrorCode.not_found,
}
MESSAGES = {
    ("create_watch", "succeeded"): ("Đã đặt cảnh báo: {after}.", "Alert set: {after}."),
    ("create_watch", "undone"): ("Đã huỷ cảnh báo vừa đặt.", "The new alert is cancelled."),
    ("cancel_watch", "succeeded"): ("Đã huỷ cảnh báo {label}.", "Alert {label} cancelled."),
    ("set_notification_preference", "succeeded"): ("{title}: {after}.", "{title}: {after}."),
    ("set_notification_preference", "undone"): ("{title}: {before}.", "{title}: {before}."),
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
}


def _lang(a: Action) -> str:
    return (a.provenance or {}).get("lang", "vi")


def _message(a: Action) -> str:
    i = 0 if _lang(a) == "vi" else 1
    if a.status in (ActionStatus.failed, ActionStatus.proposed) and a.error in FAILED:
        return FAILED[a.error][i]
    template = MESSAGES.get((a.kind, a.status.value)) or MESSAGES.get(a.status.value)
    return template[i].format(**{k: v or "" for k, v in a.preview.items()}) if template else ""


def _result(a: Action) -> ActionResult:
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
    )


async def _locked(
    s: AsyncSession, member: Member, action_id: uuid.UUID, lock: bool = True
) -> tuple[Message, Action]:
    """The answer holding the action (row-locked unless `lock` is off), only within the caller's
    own conversations."""
    # shortcut: JSONB containment with no index, narrowed by the caller's conversations; move
    # actions to tb_action (Phase 3) or add a GIN index once one user has thousands of answers.
    q = (
        select(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(
            Conversation.user_id == member.user_id,
            Conversation.home_id == member.home_id,
            Message.role == "assistant",
            Message.reply.contains({"actions": [{"id": str(action_id)}]}),
        )
    )
    m = await s.scalar(q.with_for_update(of=Message) if lock else q)
    if m is None:
        raise ActionNotFoundError
    found = next(a for a in m.reply["actions"] if a["id"] == str(action_id))
    return m, Action.model_validate(found)


async def _save(s: AsyncSession, m: Message, a: Action) -> None:
    a.updated_at = datetime.now(UTC)
    stored = a.model_dump(mode="json")
    m.reply = {
        **m.reply,
        "actions": [stored if x["id"] == stored["id"] else x for x in m.reply["actions"]],
    }
    await s.commit()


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
    if a.kind == "create_watch" and undo:
        name, args, sql = "cancel_watch", {"watch_id": a.result["watch_id"]}, None
    else:
        name, args = a.kind, dict(a.args)
        sql = args.pop("sql", None)
    out, ok, _ = await tool_client.call(ctx, name, args, key, sql=sql)
    d = out.data if isinstance(out.data, dict) else {}
    if not ok:
        return {"error": str(d.get("error")), "value_now": d.get("value_now")}, str(d.get("error"))
    keep = ("watch_id", "label", "condition", "value_now", "last_day")
    result = {k: d[k] for k in keep if k in d}
    if out.widgets:
        result["widget"] = out.widgets[0].model_dump(mode="json")
    return result, None


def _record(s: AsyncSession, m: Message, name: str, args: dict, ok: bool, sql: str | None) -> None:
    s.add(ToolCall(message_id=m.id, tool=name, input=args, sql_text=sql, ok=ok, duration_ms=0))


async def confirm(s: AsyncSession, member: Member, action_id: uuid.UUID) -> ActionResult:
    """Execute a proposal once (D6): the model is not called and the key is action:<id>."""
    m, a = await _locked(s, member, action_id)
    now = datetime.now(UTC)
    if a.status == ActionStatus.succeeded:
        await s.rollback()
        return _result(a)  # a double tap or a retried request: the same answer
    if a.status == ActionStatus.executing and now - (a.updated_at or now) < STUCK:
        await s.rollback()
        raise ConflictError("This action is still running", code="action_running")
    if a.status not in (ActionStatus.proposed, ActionStatus.executing):
        await s.rollback()
        raise ConflictError("This action can no longer be confirmed", code="action_conflict")
    # An attempt that did not reach energy may still have run there: retried, never expired.
    if a.status == ActionStatus.proposed and now >= a.expires_at and a.error != ErrorCode.upstream:
        a.status, a.error = ActionStatus.expired, ErrorCode.expired
        await _save(s, m, a)
        return _result(a)
    why = ErrorCode.invalid_args if _hash(a.args) != a.args_hash else _forbidden(member, a)
    if why:
        a.status, a.error = ActionStatus.failed, why
        await _save(s, m, a)
        return _result(a)
    a.status, a.error = ActionStatus.executing, None
    await _save(s, m, a)  # unlocked while energy works (a custom watch can take 2 minutes)

    result, error = await _run(member, a)

    if error == tool_client.BUSY:  # an earlier run still holds the key: it will finish this
        raise ConflictError("This action is still running", code="action_running")
    m, a = await _locked(s, member, action_id)
    if a.status != ActionStatus.executing:  # a stale retry finished it meanwhile
        await s.rollback()
        return _result(a)
    if error == tool_client.UNAVAILABLE:
        # Not known to have run: back to proposed; a new confirm reuses the same key.
        a.status, a.error = ActionStatus.proposed, ErrorCode.upstream
        await _save(s, m, a)
        return _result(a)
    if error:
        a.status, a.error = ActionStatus.failed, _CODES.get(error, ErrorCode.invalid_args)
        a.result = result
    else:
        a.status, a.result = ActionStatus.succeeded, result
        if a.kind == "create_watch":
            a.target = Target(key="alerts", params={"watch": result["watch_id"]})
        if KINDS[a.kind].undoable:
            a.undo = {"until": (now + UNDO_FOR).isoformat()}
    _record(s, m, a.kind, a.args, error is None, a.args.get("sql"))  # each call keeps its SQL
    await _save(s, m, a)
    return _result(a)


async def cancel(s: AsyncSession, member: Member, action_id: uuid.UUID) -> ActionResult:
    m, a = await _locked(s, member, action_id)
    if a.status == ActionStatus.cancelled:
        await s.rollback()
        return _result(a)
    # An attempt that did not reach energy may have run: confirm again to settle it first.
    if a.status != ActionStatus.proposed or a.error == ErrorCode.upstream:
        await s.rollback()
        raise ConflictError("Only a proposal can be dismissed", code="action_conflict")
    a.status = ActionStatus.cancelled
    await _save(s, m, a)
    return _result(a)


async def undo(s: AsyncSession, member: Member, action_id: uuid.UUID) -> ActionResult:
    """Reverse a done action within its window, holding the row: the undo calls are short."""
    m, a = await _locked(s, member, action_id)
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
    if error and error != GONE:  # an alert the user removed already is undone too
        await s.rollback()
        raise ConflictError("The undo did not go through; try again", code="undo_failed")
    a.status = ActionStatus.undone
    a.result = {**(a.result or {}), "undo": result}
    _record(s, m, f"{a.kind}:undo", a.args, True, None)  # the undo runs no query
    await _save(s, m, a)
    return _result(a)


# ---- a spoken reply to the card (T5b, spec D4b) ----


async def classify(
    s: AsyncSession, member: Member, action_id: uuid.UUID, transcript: str, locale: str
) -> reply.Verdict:
    """What a spoken reply means for this pending card. Never runs it: a `confirm` only tells the
    client it may call confirm, and only for an action that can be undone (D3)."""
    m, a = await _locked(s, member, action_id, lock=False)
    if a.status != ActionStatus.proposed or a.expires_at <= datetime.now(UTC):
        raise ConflictError(
            "This action is no longer waiting for an answer", code="action_conflict"
        )
    await s.commit()  # no transaction, and so no pooled connection, while the model thinks
    verdict, usage = await reply.judge(a.preview, transcript, locale, KINDS[a.kind].undoable)
    if usage is not None:
        # re-read under a row lock: two replies to one card both count
        m = await s.get(Message, m.id, with_for_update=True, populate_existing=True)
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
