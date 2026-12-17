"""Wappi's plan and alert-feedback writes (wappi-actions Phase 2): start_plan, plan_progress,
stop_plan with its undo-only `discard`, alert_feedback, over POST /internal/tools/{name}."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from sqlalchemy import text

from app.database import SessionLocal
from app.modules.billing.services.device_forecast import (
    Advice,
    Day,
    DeviceForecast,
    DeviceForecasts,
)
from app.modules.insight.services import plans as plans_service
from app.modules.insight.services.plans import progress
from app.modules.tools.services import tools

ICT = ZoneInfo("Asia/Ho_Chi_Minh")
SVC = {"x-service-key": "svc-key"}
URL = "/api/v1/internal/tools/{}"


def _dev(name, device_id, advice):
    return DeviceForecast(
        *(device_id, name, "kettle", False, "model", "medium", 32.5, 14),
        [Day(date(2026, 11, 23), Decimal("0.4"), None, None, Decimal(1200))],
        *(Decimal("3.2"), Decimal("2.4"), Decimal("4.0"), Decimal(9600), None),
        advice,
    )


def _forecasts(devices):
    async def forecasts(*a):
        return DeviceForecasts(date(2026, 11, 30), date(2026, 11, 23), devices)

    return forecasts


def body(me, args, **extra):
    return {"home_id": str(me.home_id), "user_id": str(me.user_id), "args": args, **extra}


def key():
    return SVC | {"idempotency-key": f"action:{uuid.uuid4()}"}


async def _device(home_id, name="Kettle"):
    async with SessionLocal() as s, s.begin():
        return await s.scalar(
            text(
                "INSERT INTO public.tb_device (home_id, device_type_code, name, origin) "
                "VALUES (:h, 'kettle', :n, 'manual') RETURNING id"
            ),
            {"h": home_id, "n": name},
        )


def _stub(monkeypatch, today: date, devices):
    async def forecast(s, home_id, now):
        return SimpleNamespace(
            period_start=today - timedelta(days=5),
            period_end=today + timedelta(days=20),
            kwh=Decimal("400"),
            amount=Decimal("1234567"),
        )

    async def bundle(s, home_id):
        stamp = (datetime.now(UTC) - timedelta(days=3)).strftime("%Y%m%d%H%M%S")
        return SimpleNamespace(version=f"ctx-v2-{stamp}", residuals=[1.0, 3.0] * 10)

    monkeypatch.setattr(plans_service, "forecast_bill", forecast)
    monkeypatch.setattr(plans_service, "active_bundle", bundle)
    monkeypatch.setattr(tools, "forecast_bill", forecast)
    monkeypatch.setattr(tools, "device_forecasts", _forecasts(devices))


async def _home(make_member, monkeypatch, role="owner"):
    """A member, a kettle and a washer that today's advice names, and two advice ids."""
    me = await make_member(role)
    kettle = [Advice("kettle_fill", Decimal("0.96"), Decimal(5100), None, {"share": 30})]
    washer = [Advice("fewer_runs", Decimal("4.5"), Decimal(12000), 3, {"runs": 5})]
    k = _dev("Kettle", await _device(me.home_id), kettle)
    w = _dev("Washer", await _device(me.home_id, "Washer"), washer)
    _stub(monkeypatch, datetime.now(ICT).date(), [k, w])
    return me, [f"{k.device_id}.kettle_fill", f"{w.device_id}.fewer_runs"]


async def _plans(me) -> list:
    async with SessionLocal() as s:
        return (
            await s.execute(
                text(
                    "SELECT id, status, start_on, actions, days FROM public.tb_savings_plan "
                    "WHERE user_id = :u"
                ),
                {"u": me.user_id},
            )
        ).all()


async def test_start_plan_dry_run_saves_nothing(client, make_member, monkeypatch):
    me, ids = await _home(make_member, monkeypatch)
    r = await client.post(
        URL.format("start_plan"), headers=SVC, json=body(me, {"actions": ids}, dry_run=True)
    )
    assert r.status_code == 200 and r.json()["ok"], r.text
    d = r.json()["data"]
    assert d["would_start"] and "plan_id" not in d
    assert (d["target_kwh"], d["target_vnd"]) == (5.46, 17100)
    assert d["end_on"] == (datetime.now(ICT).date() + timedelta(days=20)).isoformat()
    assert await _plans(me) == []


async def test_start_plan_rebuilds_the_actions_on_the_server(client, make_member, monkeypatch):
    me, ids = await _home(make_member, monkeypatch)
    r = await client.post(URL.format("start_plan"), headers=key(), json=body(me, {"actions": ids}))
    assert r.json()["ok"], r.text
    d = r.json()["data"]
    [plan] = await _plans(me)
    assert d["started"] and d["plan_id"] == str(plan.id)
    assert plan.status == "active" and plan.start_on == datetime.now(ICT).date()
    kettle, washer = plan.actions
    assert kettle["key"] == "kettle_fill" and kettle["device_id"] == ids[0].split(".")[0]
    assert (kettle["kwh"], kettle["amount"], kettle["watts"]) == (0.96, 5100, None)
    assert kettle["label"].startswith("Kettle")
    assert (washer["kwh"], washer["amount"]) == (4.5, 12000)
    # the budget the follow-up offers: the cycle's forecast bill less the plan's saving
    assert d["budget_vnd"] == 1217000


async def test_start_plan_refusals(client, make_member, monkeypatch):
    me, ids = await _home(make_member, monkeypatch)
    many = await client.post(
        URL.format("start_plan"), headers=SVC, json=body(me, {"actions": ids * 2 + ["a.b", "c.d"]},
                                                          dry_run=True)
    )  # fmt: skip
    assert many.json()["data"]["error"] == "too_many"
    stale = await client.post(
        URL.format("start_plan"), headers=SVC, json=body(me, {"actions": ["x.y"]}, dry_run=True)
    )
    assert not stale.json()["ok"] and "device_forecast" in stale.json()["data"]["error"]
    assert (await client.post(URL.format("start_plan"), headers=key(),
                              json=body(me, {"actions": ids}))).json()["ok"]  # fmt: skip
    again = await client.post(
        URL.format("start_plan"), headers=SVC, json=body(me, {"actions": ids}, dry_run=True)
    )
    assert again.json()["data"]["error"] == "plan_exists"
    viewer = await client.post(
        URL.format("start_plan"), headers=key(), json=body(me, {"actions": ids}, read_only=True)
    )
    assert "read-only" in viewer.json()["data"]["error"]


def _plan(days, sigma=1.0, start=date(2026, 12, 1), end=date(2026, 12, 31)):
    actions = [{"kwh": 3.0, "amount": 9000}, {"kwh": 1.0, "amount": 3000}]
    return SimpleNamespace(
        id=uuid.uuid4(), start_on=start, end_on=end, sigma=sigma, actions=actions, days=days
    )


def test_progress_sums_the_frozen_days_and_judges_them_by_the_band():
    days = {f"2026-12-0{i}": {"expected": 10.0, "actual": 8.5} for i in range(1, 5)}
    p = progress(_plan(days), date(2026, 12, 5))
    assert (p["days_measured"], p["days_left"]) == (4, 27)
    assert (p["expected_kwh"], p["actual_kwh"], p["saved_kwh"]) == (40.0, 34.0, 6.0)
    assert p["saved_vnd"] == 18000  # at the price its actions were priced at
    assert (p["target_kwh"], p["target_vnd"]) == (4.0, 12000)
    assert p["band_kwh"] == 4.0 and p["verdict"] == "saving"  # 2 × 1 × √4
    assert progress(_plan(days, sigma=2.0), date(2026, 12, 5))["verdict"] == "early"
    worse = {k: {"expected": 8.0, "actual": 10.0} for k in days}
    assert progress(_plan(worse), date(2026, 12, 5))["verdict"] == "more"
    fresh = progress(_plan({}, sigma=None), date(2026, 12, 31))
    assert fresh["band_kwh"] is None and fresh["verdict"] == "early" and fresh["days_left"] == 1
    assert progress(_plan({}), date(2027, 1, 3))["days_left"] == 0


async def _start(client, me, ids) -> str:
    r = await client.post(URL.format("start_plan"), headers=key(), json=body(me, {"actions": ids}))
    return r.json()["data"]["plan_id"]


async def test_plan_progress_widget_links_the_plan(client, make_member, monkeypatch):
    me, ids = await _home(make_member, monkeypatch)
    none = await client.post(URL.format("plan_progress"), headers=SVC, json=body(me, {}))
    assert none.json()["ok"] and "no active plan" in none.json()["data"]["note"]
    plan_id = await _start(client, me, ids)
    r = await client.post(URL.format("plan_progress"), headers=SVC, json=body(me, {}))
    got = r.json()
    assert got["ok"] and got["data"]["plan_id"] == plan_id
    [w] = got["widgets"]
    assert w["kind"] == "plan_progress" and w["id"] == plan_id
    assert w["target_kwh"] == 5.46 and w["days_measured"] == 0


async def test_stop_plan_dry_run_names_the_plan_and_keeps_it(client, make_member, monkeypatch):
    me, ids = await _home(make_member, monkeypatch)
    plan_id = await _start(client, me, ids)
    r = await client.post(URL.format("stop_plan"), headers=SVC, json=body(me, {}, dry_run=True))
    assert r.json()["data"]["would_stop"] and r.json()["data"]["plan_id"] == plan_id
    assert [p.status for p in await _plans(me)] == ["active"]
    other = await client.post(
        URL.format("stop_plan"), headers=key(), json=body(me, {"plan_id": str(uuid.uuid4())})
    )
    assert not other.json()["ok"]  # only the plan the card named
    r = await client.post(URL.format("stop_plan"), headers=key(), json=body(me, {}))
    assert r.json()["data"]["stopped"] and not r.json()["data"]["discarded"]
    assert [p.status for p in await _plans(me)] == ["stopped"]


async def test_discard_removes_a_plan_with_no_frozen_day(client, make_member, monkeypatch):
    me, ids = await _home(make_member, monkeypatch)
    plan_id = await _start(client, me, ids)
    r = await client.post(
        URL.format("stop_plan"), headers=key(), json=body(me, {"plan_id": plan_id}, discard=True)
    )
    assert r.json()["data"]["discarded"], r.json()
    assert await _plans(me) == []
    # once a day is frozen the plan has a record: discard only stops it
    plan_id = await _start(client, me, ids)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "UPDATE public.tb_savings_plan SET days = "
                '\'{"2026-12-01": {"expected": 9, "actual": 8}}\' WHERE id = :i'
            ),
            {"i": plan_id},
        )
    r = await client.post(
        URL.format("stop_plan"), headers=key(), json=body(me, {"plan_id": plan_id}, discard=True)
    )
    assert r.json()["data"]["stopped"] and not r.json()["data"]["discarded"]
    assert [p.status for p in await _plans(me)] == ["stopped"]


async def _alert(home_id) -> uuid.UUID:
    async with SessionLocal() as s, s.begin():
        return await s.scalar(
            text(
                "INSERT INTO public.tb_alert (home_id, kind, severity, status, ts, dedup_key) "
                "VALUES (:h, 'standby_high', 'info', 'open', now(), gen_random_uuid()::text) "
                "RETURNING id"
            ),
            {"h": home_id},
        )


async def test_alerts_name_their_id_and_alert_feedback_records_not_anomaly(client, make_member):
    me = await make_member("owner")
    alert_id = await _alert(me.home_id)
    listed = await client.post(URL.format("alerts"), headers=SVC, json=body(me, {}))
    assert listed.json()["data"][0]["alert_id"] == str(alert_id)

    args = {"alert_id": str(alert_id)}
    dry = await client.post(
        URL.format("alert_feedback"), headers=SVC, json=body(me, args, dry_run=True)
    )
    assert dry.json()["data"]["would_record"] and dry.json()["data"]["kind"] == "standby_high"
    sql = "SELECT verdict FROM public.tb_alert_feedback WHERE alert_id = :a"
    async with SessionLocal() as s:
        assert await s.scalar(text(sql), {"a": alert_id}) is None
    r = await client.post(URL.format("alert_feedback"), headers=key(), json=body(me, args))
    assert r.json()["ok"] and r.json()["data"]["recorded"]
    async with SessionLocal() as s:
        assert await s.scalar(text(sql), {"a": alert_id}) == "not_anomaly"

    stranger = await make_member("owner")
    r = await client.post(URL.format("alert_feedback"), headers=key(), json=body(stranger, args))
    assert not r.json()["ok"] and "alerts" in r.json()["data"]["error"]


async def test_stop_acts_on_the_row_it_locked_never_a_newer_plan(client, make_member, monkeypatch):
    me, ids = await _home(make_member, monkeypatch)
    first = await _start(client, me, ids)
    read = tools.current_plan
    newer = {}

    async def stale(s, user_id, home_id):
        plan = await read(s, user_id, home_id)
        # meanwhile, on the web: this plan is stopped and a new one started
        async with SessionLocal() as other, other.begin():
            await other.execute(
                text("UPDATE public.tb_savings_plan SET status = 'stopped' WHERE id = :i"),
                {"i": first},
            )
            newer["id"] = await other.scalar(
                text(
                    "INSERT INTO public.tb_savings_plan (user_id, home_id, start_on, end_on, "
                    "model_version, bias, forecast_kwh, actions, days) SELECT user_id, home_id, "
                    "start_on, end_on, model_version, bias, forecast_kwh, actions, '{}' "
                    "FROM public.tb_savings_plan WHERE id = :i RETURNING id"
                ),
                {"i": first},
            )
        return plan

    monkeypatch.setattr(tools, "current_plan", stale)
    r = await client.post(URL.format("stop_plan"), headers=key(), json=body(me, {"plan_id": first}))
    assert not r.json()["ok"]  # the card's plan is gone; the newer one is not the card's
    statuses = {str(p.id): p.status for p in await _plans(me)}
    assert statuses[str(newer["id"])] == "active"
