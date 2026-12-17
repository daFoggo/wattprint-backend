"""Proactive proposals (Phase 3, plan.md P5): a money watch's alert becomes a prepared card in a new
conversation; nothing runs until the user confirms it."""

import json
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, text
from wattprint_common import events
from wattprint_common.exceptions import AppError

from copilot_service import consumers
from copilot_service.database import SessionLocal
from copilot_service.models import ActionRow, Conversation, Message
from copilot_service.services import tool_client
from copilot_service.services.toolkit import Outcome

from .conftest import PLAN_ID


def opened(member, *, metric="forecast_vnd", op="gt", owner=True, kind="watch_hit"):
    payload = {"watch_id": str(uuid.uuid4()), "metric": metric, "label": "Tiền điện", "op": op,
               "threshold": 500000.0, "unit": "vnd", "repeat": True, "value": 612000.0}  # fmt: skip
    return {
        "event_id": str(uuid.uuid4()),
        "alert_id": str(uuid.uuid4()),
        "home_id": str(member.home_id),
        "kind": kind,
        "severity": "warning",
        "payload": payload,
        "dedup_key": f"watch:{payload['watch_id']}",
        "watch_owner_id": str(member.user_id) if owner else None,
    }


def known(energy, member, role="owner", consent=True, detail="hourly"):
    energy.members[str(member.user_id)] = {
        "role": role,
        "detail": detail,
        "home_id": str(member.home_id),
        "wappi_consent": consent,
    }


async def deliver(body):
    return await events.handle_message(
        SessionLocal,
        consumers.PROACTIVE,
        uuid.UUID(body["event_id"]),
        body,
        consumers.proactive_alert,
    )


async def proposals(member):
    async with SessionLocal() as s:
        rows = await s.execute(
            select(ActionRow, Message)
            .join(Message, Message.id == ActionRow.message_id)
            .join(Conversation, Conversation.id == Message.conversation_id)
            .where(Conversation.user_id == member.user_id)
        )
        return [(a, m) for a, m in rows]


async def ready_events(member):
    async with SessionLocal() as s:
        raw = await s.scalars(
            text(
                "SELECT payload::text FROM public.tb_outbox WHERE "
                "routing_key = 'copilot.proposal.ready' AND payload->>'user_id' = :u"
            ),
            {"u": str(member.user_id)},
        )
        return [json.loads(r) for r in raw]


async def test_a_forecast_over_budget_prepares_a_plan_card_that_waits_for_a_tap(
    client, make_member, energy
):
    me = await make_member("owner")
    known(energy, me)
    before = datetime.now(UTC)
    assert await deliver(opened(me)) == "done"

    ((row, msg),) = await proposals(me)
    a = row.body
    assert (row.kind, row.status) == ("start_plan", "proposed")
    assert a["args"] == {"actions": ["d2.cold", "d1.kettle", "d2.full"]}  # top 3 by VND saved
    assert a["provenance"]["source"] == "system"
    expires = datetime.fromisoformat(a["expires_at"])
    assert before + timedelta(hours=23) < expires <= datetime.now(UTC) + timedelta(hours=24)
    assert msg.role == "assistant" and msg.content and "actions" not in msg.reply
    assert energy.plan is None  # only the dry run ran: no plan before the tap
    (ev,) = await ready_events(me)
    assert ev["conversation_id"] == str(msg.conversation_id)
    assert (ev["action_id"], ev["home_id"], ev["kind"]) == (a["id"], str(me.home_id), "start_plan")

    # the conversation opens with the card, and confirming it starts the plan
    r = await client.get(f"/api/v1/copilot/conversations/{msg.conversation_id}", headers=me.headers)
    (shown,) = [m for m in r.json()["messages"] if m["role"] == "assistant"]
    assert [x["id"] for x in shown["reply"]["actions"]] == [a["id"]]
    r = await client.post(f"/api/v1/copilot/actions/{a['id']}/confirm", headers=me.headers)
    assert r.status_code == 200 and r.json()["status"] == "succeeded", r.text
    assert energy.plan == PLAN_ID


async def test_a_running_plan_offers_tier_alerts_and_then_nothing(make_member, energy):
    me = await make_member("owner")
    known(energy, me)
    energy.plan = PLAN_ID
    await deliver(opened(me, metric="bill_vnd"))
    ((row, _),) = await proposals(me)
    assert row.kind == "set_notification_preference"
    assert row.body["args"] == {"field": "notify_tier", "enabled": True}

    other = await make_member("owner")
    known(energy, other)
    energy.prefs["notify_tier"] = True
    await deliver(opened(other))
    assert await proposals(other) == [] and await ready_events(other) == []


@pytest.mark.parametrize(
    ("event", "member"),
    [
        ({"metric": "today_kwh"}, {}),
        ({"metric": "bill_kwh"}, {}),
        ({"op": "lt"}, {}),
        ({"owner": False}, {}),
        ({"kind": "standby_high"}, {}),
        ({}, {"role": "viewer"}),
        ({}, {"consent": False}),
        ({}, None),  # no longer a member of the home
    ],
    ids=["kwh", "bill-kwh", "below", "no-owner", "not-a-watch", "viewer", "no-consent", "left"],
)
async def test_nothing_is_proposed_outside_a_consenting_members_money_watch(
    make_member, energy, event, member
):
    me = await make_member("owner")
    if member is not None:
        known(energy, me, **member)
    assert await deliver(opened(me, **event)) == "done"
    assert await proposals(me) == [] and await ready_events(me) == []


async def test_the_same_alert_twice_prepares_one_card(make_member, energy):
    me = await make_member("owner")
    known(energy, me)
    body = opened(me)
    assert (await deliver(body), await deliver(body)) == ("done", "duplicate")
    assert len(await proposals(me)) == 1


async def test_a_second_money_alert_while_a_card_waits_adds_nothing(make_member, energy):
    me = await make_member("owner")
    known(energy, me)
    await deliver(opened(me, metric="bill_vnd"))
    await deliver(opened(me, metric="forecast_vnd"))  # same run, the other watch
    assert len(await proposals(me)) == 1 and len(await ready_events(me)) == 1


def _unavailable(real, tool):
    async def call(ctx, name, args, *a, **kw):
        if name == tool:
            return Outcome({"error": tool_client.UNAVAILABLE}, name), False, 0
        return await real(ctx, name, args, *a, **kw)

    return call


@pytest.mark.parametrize("away", ["account", "energy", "plan-dry-run", "notification"])
async def test_a_service_away_leaves_the_event_to_be_delivered_again(
    make_member, energy, monkeypatch, away
):
    me = await make_member("owner")
    known(energy, me)
    body = opened(me)
    with monkeypatch.context() as mp:
        if away == "account":
            energy.down = True
        elif away == "energy":
            mp.setattr(tool_client, "call", _unavailable(tool_client.call, "plan_progress"))
        elif away == "plan-dry-run":
            mp.setattr(tool_client, "call", _unavailable(tool_client.call, "start_plan"))
        else:
            energy.plan = PLAN_ID  # so the tier switch is drafted, which reads notification

            async def patch(user_id, changes):
                raise AppError("down", code="notification_failed")

            mp.setattr(tool_client, "patch_preferences", patch)
        with pytest.raises(AppError):
            await deliver(body)
    assert await proposals(me) == []
    energy.down = False
    assert await deliver(body) == "done"  # the redelivery is not taken for a duplicate
    assert len(await proposals(me)) == 1
