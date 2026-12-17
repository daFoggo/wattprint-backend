"""Wappi in-app action contract: one definition for copilot, Expo and Next.

Flow: the model proposes (`Action`, status `proposed`), the user confirms, the server executes and
answers with an `ActionResult`. Client-only commands (theme, language, navigate) travel as
`UiCommand`.
`contract_schema()` is snapshotted in docs/work/2026-12-17-wappi-actions/contract.schema.json;
the clients copy that file, so regenerate it after any change here
(`python -m wattprint_common.actions <path>`).
"""

import json
import sys
import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

CAPABILITY = "actions_v1"  # a client sends it in ChatIn.capabilities to see write tools and events
PROPOSAL_TTL_MINUTES = 10
# A proposal Wappi prepares unasked (provenance.source "system") waits for a push to be read.
SYSTEM_PROPOSAL_TTL_HOURS = 24

Tier = Literal[
    0, 1, 2
]  # 0 read or navigate, 1 client-local and reversible, 2 server write: confirm
Locus = Literal["server", "client"]
Need = Literal["writable", "hourly", "owner"]
# writable: the member role may write. hourly: home detail is hourly.
# owner: acts on the user's own row.


class ActionStatus(StrEnum):
    proposed = "proposed"
    executing = "executing"
    succeeded = "succeeded"
    failed = "failed"
    cancelled = "cancelled"
    expired = "expired"
    undone = "undone"


class Resource(StrEnum):
    """What a result changed; clients map each to their own cache keys."""

    watches = "watches"
    alerts = "alerts"
    plan = "plan"
    notification_prefs = "notification_prefs"
    notifications = "notifications"


class ErrorCode(StrEnum):
    invalid_args = "invalid_args"
    forbidden = "forbidden"  # role or consent no longer allows it
    needs_hourly = "needs_hourly"
    already_crossed = "already_crossed"
    duplicate = "duplicate"  # an equal watch already runs
    plan_exists = "plan_exists"
    too_many = "too_many"
    not_found = "not_found"
    expired = "expired"
    conflict = "conflict"  # not in a state that allows this
    upstream = "upstream"


# ---- targets: semantic deep links, each client maps them to its own routes ----

# key -> params it accepts. `add` is a list of UUIDs; every other param is one UUID.
TARGET_PARAMS: dict[str, frozenset[str]] = {
    "alerts": frozenset({"watch"}),
    "device": frozenset({"id"}),
    "devices": frozenset(),
    "bill": frozenset(),
    "bill.forecast": frozenset(),
    "stats": frozenset(),
    "stats.standby": frozenset(),
    "stats.peers": frozenset(),
    "plan": frozenset(),
    "plan.new": frozenset({"add"}),
    "plan.record": frozenset({"id"}),
    "notifications": frozenset(),
    "settings.notifications": frozenset(),
    "settings.privacy": frozenset(),
    "settings.home": frozenset(),
    "settings.account": frozenset(),
}
TargetKey = Literal[
    "alerts",
    "device",
    "devices",
    "bill",
    "bill.forecast",
    "stats",
    "stats.standby",
    "stats.peers",
    "plan",
    "plan.new",
    "plan.record",
    "notifications",
    "settings.notifications",
    "settings.privacy",
    "settings.home",
    "settings.account",
]
_REQUIRED_PARAMS = {"device": {"id"}, "plan.record": {"id"}}
_UUID_LIST = TypeAdapter(list[uuid.UUID])


class Target(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: TargetKey
    params: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_params(self) -> Target:
        unknown = set(self.params) - TARGET_PARAMS[self.key]
        missing = _REQUIRED_PARAMS.get(self.key, set()) - set(self.params)
        if unknown or missing:
            raise ValueError(f"{self.key}: unknown {sorted(unknown)} missing {sorted(missing)}")
        for name, value in self.params.items():
            if name == "add":
                _UUID_LIST.validate_python(value)
            else:
                uuid.UUID(str(value))  # raises ValueError -> ValidationError
        return self


# ---- action kinds ----


class KindSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    tier: Tier
    locus: Locus
    # Only undoable server actions may be confirmed by voice; the rest need a tap.
    undoable: bool
    needs: frozenset[Need]


def _k(tier: Tier, locus: Locus, undoable: bool, *needs: Need) -> KindSpec:
    return KindSpec(tier=tier, locus=locus, undoable=undoable, needs=frozenset(needs))


KINDS: dict[str, KindSpec] = {
    "create_watch": _k(2, "server", True, "writable"),
    "cancel_watch": _k(2, "server", False, "writable", "owner"),
    "set_notification_preference": _k(2, "server", True, "owner"),
    "start_plan": _k(2, "server", True, "writable"),
    "stop_plan": _k(2, "server", False, "writable", "owner"),
    "alert_feedback": _k(2, "server", False, "writable", "owner"),  # core: WritableMembership
    "navigate": _k(0, "client", False),
    "set_theme": _k(1, "client", True),
    "set_language": _k(1, "client", True),
}
KindName = Literal[
    "create_watch",
    "cancel_watch",
    "set_notification_preference",
    "start_plan",
    "stop_plan",
    "alert_feedback",
    "navigate",
    "set_theme",
    "set_language",
]
# Watch metrics that need hourly data (core answers needs_hourly under detail=daily).
HOURLY_METRICS = frozenset({"power_w", "device_power_w"})


def needs_for(kind: str, args: dict[str, Any]) -> frozenset[Need]:
    needs = KINDS[kind].needs
    if kind == "create_watch" and args.get("metric") in HOURLY_METRICS:
        needs |= {"hourly"}
    return needs


# ---- wire models ----


class Action(BaseModel):
    """A proposal: the `action_proposal` event, and reply.actions[] of the `done` event and of
    the history (stored in its own row, ai.ai_action)."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    kind: KindName
    tier: Tier
    status: ActionStatus = ActionStatus.proposed
    args: dict[str, Any]
    args_hash: str  # sha256 of the canonical args; confirm refuses args that no longer match
    preview: dict[str, Any] = Field(
        description="Server-computed card content, never LLM prose. create_watch: title, label, "
        "device, before, after, value_now, value_now_text, last_day (YYYY-MM-DD) and repeat "
        "(bool: alerts again each day, billing cycle or device run, or once then stops)."
    )
    expires_at: datetime
    # When the status last changed: an execution stuck longer than 2 minutes is retried.
    updated_at: datetime | None = None
    result: dict[str, Any] | None = None
    target: Target | None = None
    undo: dict[str, Any] | None = None
    provenance: dict[str, Any] | None = Field(
        None,
        description="Where the proposal came from. source: chat (an answer), follow_up (after "
        "another action; `after` is its id) or system (prepared unasked after a money alert, in "
        "a new conversation opened from a push; `alert` is the alert id; it expires "
        "SYSTEM_PROPOSAL_TTL_HOURS after it was made, not PROPOSAL_TTL_MINUTES).",
    )
    error: ErrorCode | None = None


class ActionResult(BaseModel):
    """Body of confirm, cancel and undo, and the `action_result` event of
    GET /copilot/actions/{id}/events, sent once the action is no longer executing."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    status: ActionStatus
    result: dict[str, Any] | None = None
    undo: dict[str, Any] | None = None
    target: Target | None = None
    resources: list[Resource] = Field(default_factory=list)
    message: str | None = None
    error: ErrorCode | None = None
    # A new proposal the result offers (after start_plan: a budget alert), stored with the
    # answer and confirmed on its own: never a second step of this action.
    follow_up: Action | None = None


class UiCommand(BaseModel):
    """The `ui_command` SSE event: a client-only change. `auto` navigates without a tap."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    kind: Literal["navigate", "set_theme", "set_language"]
    target: Target | None = None
    value: Literal["light", "dark", "system", "vi", "en"] | None = None
    auto: bool = False

    @model_validator(mode="after")
    def _check_shape(self) -> UiCommand:
        allowed = {
            "navigate": None,
            "set_theme": {"light", "dark", "system"},
            "set_language": {"vi", "en"},
        }[self.kind]
        if self.kind == "navigate":
            if self.target is None or self.value is not None:
                raise ValueError("navigate takes a target and no value")
        elif self.target is not None or self.value not in allowed:
            raise ValueError(f"{self.kind} takes a value in {sorted(allowed)}")
        return self


def contract_schema() -> dict[str, Any]:
    models = (Action, ActionResult, UiCommand, Target)
    schemas = {m.__name__: m.model_json_schema(ref_template="#/$defs/{model}") for m in models}
    defs: dict[str, Any] = {}
    for schema in schemas.values():
        defs.update(schema.pop("$defs", {}))
    return {
        "capability": CAPABILITY,
        "proposal_ttl_minutes": PROPOSAL_TTL_MINUTES,
        "system_proposal_ttl_hours": SYSTEM_PROPOSAL_TTL_HOURS,
        "kinds": {
            k: json.loads(v.model_dump_json()) | {"needs": sorted(v.needs)}
            for k, v in KINDS.items()
        },
        "hourly_metrics": sorted(HOURLY_METRICS),
        "target_params": {k: sorted(v) for k, v in TARGET_PARAMS.items()},
        "models": schemas,
        "$defs": defs,
    }


if __name__ == "__main__":
    out = json.dumps(contract_schema(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
    else:
        sys.stdout.write(out)
