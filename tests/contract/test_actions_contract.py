"""The Wappi in-app action contract. The JSON schema snapshot is what Expo and Next copy:
change actions.py, then regenerate it with `python -m wattprint_common.actions <snapshot path>`."""

import json
import uuid
from pathlib import Path

import pytest
from pydantic import ValidationError
from wattprint_common import actions
from wattprint_common.actions import (
    KINDS,
    Action,
    ActionStatus,
    Target,
    UiCommand,
    needs_for,
)

SNAPSHOT = Path(__file__).parents[2] / "docs/work/2026-12-17-wappi-actions/contract.schema.json"
ID = str(uuid.uuid4())


def test_schema_snapshot_is_current():
    assert json.loads(SNAPSHOT.read_text("utf-8")) == actions.contract_schema()


def test_chat_capability_is_actions_v1():
    assert actions.CAPABILITY == "actions_v1"


def test_copilot_chat_in_takes_capabilities():
    from copilot_service.schemas.schema_copilot import ChatIn

    assert ChatIn(question="hi").capabilities == []
    assert ChatIn(question="hi", capabilities=["actions_v1"]).capabilities == ["actions_v1"]


@pytest.mark.parametrize(
    ("key", "params"),
    [
        ("alerts", {}),
        ("alerts", {"watch": ID}),
        ("device", {"id": ID}),
        ("plan.record", {"id": ID}),
        ("plan.new", {"add": [ID]}),
        ("settings.privacy", {}),
    ],
)
def test_valid_targets(key, params):
    assert Target(key=key, params=params).key == key


@pytest.mark.parametrize(
    ("key", "params"),
    [
        ("https://evil.example", {}),  # not in the allowlist
        ("device", {}),  # id is required
        ("device", {"id": "not-a-uuid"}),
        ("device", {"id": ID, "x": 1}),  # unknown param
        ("devices", {"id": ID}),  # this key takes no params
        ("alerts", {"watch": "../x"}),
    ],
)
def test_invalid_targets(key, params):
    with pytest.raises(ValidationError):
        Target(key=key, params=params)


def test_every_kind_is_consistent():
    for kind in KINDS.values():
        assert kind.tier in (0, 1, 2)
        assert kind.locus in ("server", "client")
    # tier 2 = server write that needs a confirmation; nothing else goes through confirm
    assert {k for k, v in KINDS.items() if v.tier == 2} == {
        k for k, v in KINDS.items() if v.locus == "server"
    }


def test_voice_may_confirm_only_undoable_server_actions():
    voice_ok = {k for k, v in KINDS.items() if v.locus == "server" and v.undoable}
    assert voice_ok == {"create_watch", "set_notification_preference", "start_plan"}
    for name in ("cancel_watch", "stop_plan", "alert_feedback"):
        assert not KINDS[name].undoable


def test_home_writes_need_a_writable_role():
    # each matches the core route's WritableMembership; a demo viewer reaches none of them
    for name in ("create_watch", "cancel_watch", "alert_feedback"):
        assert "writable" in KINDS[name].needs
    # core's plan routes take any Membership; Wappi keeps plans for members who may write
    # (a demo viewer's plan would change the shared demo home's page)
    for name in ("start_plan", "stop_plan"):
        assert "writable" in KINDS[name].needs


def test_only_home_writes_are_closed_to_viewers():
    # a notification switch is the user's own row: a viewer may change it
    assert KINDS["set_notification_preference"].needs == {"owner"}


def test_hourly_need_depends_on_the_metric():
    assert "hourly" in needs_for("create_watch", {"metric": "power_w"})
    assert "hourly" not in needs_for("create_watch", {"metric": "bill_vnd"})
    assert "writable" in needs_for("create_watch", {})


def test_action_roundtrip_and_rejects_unknown_kind():
    a = Action(
        id=uuid.uuid4(),
        kind="create_watch",
        tier=2,
        status=ActionStatus.proposed,
        args={"metric": "bill_vnd"},
        args_hash="x",
        preview={"title": "t"},
        expires_at="2026-12-17T10:00:00Z",
    )
    assert Action.model_validate_json(a.model_dump_json()) == a
    with pytest.raises(ValidationError):
        Action(**{**a.model_dump(), "kind": "drop_table"})


def test_ui_command_values():
    UiCommand(id=uuid.uuid4(), kind="set_theme", value="dark", auto=False)
    UiCommand(id=uuid.uuid4(), kind="navigate", target={"key": "plan"}, auto=True)
    with pytest.raises(ValidationError):
        UiCommand(id=uuid.uuid4(), kind="set_theme", value="neon", auto=False)
    with pytest.raises(ValidationError):
        UiCommand(id=uuid.uuid4(), kind="set_language", value="fr", auto=False)
    with pytest.raises(ValidationError):
        UiCommand(id=uuid.uuid4(), kind="navigate", auto=True)  # navigate needs a target
