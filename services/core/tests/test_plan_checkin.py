"""Halfway through a savings plan, an event for its owner's check-in push (Phase 3 plan.md P6)."""

import json
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import text

from app.database import SessionLocal
from app.modules.insight.services import jobs

NOW = datetime(2026, 12, 10, 1, 30, tzinfo=UTC)  # 08:30 on 10/12 in Vietnam
TODAY = date(2026, 12, 10)
DAYS = {"2026-12-06": {"expected": 10, "actual": 8}, "2026-12-07": {"expected": 10, "actual": 9}}


async def _plan(me, start, end, days=DAYS, status="active"):
    async with SessionLocal() as s, s.begin():
        return await s.scalar(
            text(
                "INSERT INTO public.tb_savings_plan (user_id, home_id, start_on, end_on, status, "
                "model_version, sigma, bias, forecast_kwh, actions, days) VALUES (:u, :h, :a, :b, "
                ":st, 'v', 0.5, 0, 400, CAST(:acts AS jsonb), CAST(:days AS jsonb)) RETURNING id"
            ),
            {
                "u": me.user_id,
                "h": me.home_id,
                "a": start,
                "b": end,
                "st": status,
                "acts": '[{"kwh": 6, "amount": 18000}]',
                "days": json.dumps(days),
            },  # fmt: skip
        )


async def _events(home_id) -> list[dict]:
    async with SessionLocal() as s:
        rows = await s.scalars(
            text(
                "SELECT payload::text FROM public.tb_outbox WHERE routing_key = "
                "'energy.plan.checkin' AND payload->>'home_id' = :h ORDER BY created_at"
            ),
            {"h": str(home_id)},
        )
        return [json.loads(r) for r in rows]


async def test_a_plan_past_its_midpoint_announces_its_progress(make_member):
    me = await make_member("owner")
    plan_id = await _plan(me, TODAY - timedelta(days=5), TODAY + timedelta(days=4))
    await jobs.plan_checkins(NOW)
    [ev] = await _events(me.home_id)
    assert (ev["user_id"], ev["plan_id"]) == (str(me.user_id), str(plan_id))
    p = ev["progress"]
    assert (p["saved_kwh"], p["target_kwh"], p["days_measured"], p["days_left"]) == (3.0, 6.0, 2, 5)


@pytest.mark.parametrize("hour", [-7, 1, 3])  # 01:30, 09:30 and 11:30 in Vietnam
async def test_the_checkin_goes_out_only_in_the_morning_hour(make_member, hour):
    me = await make_member("owner")
    await _plan(me, TODAY - timedelta(days=5), TODAY + timedelta(days=4))
    await jobs.plan_checkins(NOW + timedelta(hours=hour))
    assert await _events(me.home_id) == []


@pytest.mark.parametrize(
    "start, end, days, status",
    [
        (TODAY - timedelta(days=2), TODAY + timedelta(days=7), DAYS, "active"),  # before halfway
        (TODAY - timedelta(days=9), TODAY - timedelta(days=1), DAYS, "active"),  # over
        (TODAY - timedelta(days=5), TODAY + timedelta(days=4), {}, "active"),  # no day measured
        (TODAY - timedelta(days=5), TODAY + timedelta(days=4), DAYS, "stopped"),
    ],
)
async def test_no_checkin_before_halfway_after_the_end_without_data_or_when_stopped(
    make_member, start, end, days, status
):
    me = await make_member("owner")
    await _plan(me, start, end, days, status)
    await jobs.plan_checkins(NOW)
    assert await _events(me.home_id) == []
