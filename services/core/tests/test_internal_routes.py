import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from app.config import settings
from app.database import SessionLocal, engine
from app.modules.energy.api import backfill_aggregates

KEY = {"X-Service-Key": "svc-key"}


@pytest.fixture(autouse=True)
def _key(monkeypatch):
    monkeypatch.setattr(settings, "internal_service_key", "svc-key")


@pytest.mark.parametrize(
    "path",
    [
        "/homes/{h}/weekly-summary?week=2026-W47",
        "/alerts/{a}/status",
        "/energy/outbound?user_id={u}",
    ],
)
async def test_internal_routes_refuse_without_the_service_key(client, path):
    path = path.format(h=uuid.uuid4(), u=uuid.uuid4(), a=uuid.uuid4())
    for headers in ({}, {"X-Service-Key": "wrong"}):
        r = await client.get(f"/api/v1/internal{path}", headers=headers)
        assert (r.status_code, r.json()["code"]) == (403, "service_key_invalid")


async def _readings(home_id, start, minutes, watts=100):
    async with SessionLocal() as s, s.begin():
        sid = await s.scalar(
            text(
                "INSERT INTO public.tb_series (home_id, kind, metric, unit) "
                "VALUES (:h, 'main', 'power_w', 'W') RETURNING series_id"
            ),
            {"h": home_id},
        )
        for i in range(minutes):
            await s.execute(
                text(
                    "INSERT INTO public.tb_reading (series_id, ts, value, quality) "
                    "VALUES (:s, :t, :w, 0)"
                ),
                {"s": sid, "t": start + timedelta(minutes=i), "w": watts},
            )


async def test_weekly_summary_sums_the_two_weeks_before_the_named_one(client, make_member):
    me = await make_member("owner")
    # 2026-W47 starts Monday 16 Nov 00:00 ICT; W46 is 9-15 Nov, W45 is 2-8 Nov
    await _readings(me.home_id, datetime(2026, 11, 10, 3, tzinfo=UTC), 60)  # 0.1 kWh in W46
    async with SessionLocal() as s, s.begin():
        sid = await s.scalar(
            text("SELECT series_id FROM public.tb_series WHERE home_id = :h"), {"h": me.home_id}
        )
        for i in range(120):  # 0.2 kWh in W45
            await s.execute(
                text(
                    "INSERT INTO public.tb_reading (series_id, ts, value, quality) "
                    "VALUES (:s, :t, 100, 0)"
                ),
                {"s": sid, "t": datetime(2026, 11, 4, 3, tzinfo=UTC) + timedelta(minutes=i)},
            )
        await s.execute(
            text(
                "INSERT INTO public.tb_alert (home_id, kind, severity, ts, dedup_key, payload) "
                "VALUES (:h, 'standby_high', 'info', now(), 'a', '{}'), "
                "(:h, 'standby_high', 'info', now(), 'b', '{}')"
            ),
            {"h": me.home_id},
        )
        await s.execute(
            text("UPDATE public.tb_alert SET status = 'resolved' WHERE dedup_key = 'b'")
        )
    async with engine.connect() as c:
        c = await c.execution_options(isolation_level="AUTOCOMMIT")
        await backfill_aggregates(
            c, datetime(2026, 11, 1, tzinfo=UTC), datetime(2026, 11, 16, tzinfo=UTC)
        )

    r = await client.get(
        f"/api/v1/internal/homes/{me.home_id}/weekly-summary?week=2026-W47", headers=KEY
    )
    body = r.json()
    assert r.status_code == 200
    assert set(body) == {"kwh_last", "kwh_before", "bill_kwh", "bill_amount_vnd", "open_alerts"}
    assert body["kwh_last"] == pytest.approx(0.1, rel=0.05)
    assert body["kwh_before"] == pytest.approx(0.2, rel=0.05)
    assert (body["bill_kwh"], body["bill_amount_vnd"], body["open_alerts"]) == (None, None, 1)
    r = await client.get(
        f"/api/v1/internal/homes/{me.home_id}/weekly-summary?week=2026-W46", headers=KEY
    )
    assert r.json()["kwh_last"] == pytest.approx(0.2, rel=0.05) and r.json()["kwh_before"] == 0


async def test_weekly_summary_adds_the_asking_members_running_plan(client, make_member):
    me = await make_member("owner")
    housemate = await make_member("member", home_id=me.home_id)
    today = datetime.now(UTC).date()
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_savings_plan (user_id, home_id, start_on, end_on, "
                "model_version, sigma, bias, forecast_kwh, actions, days) VALUES (:u, :h, :a, :b, "
                "'v', 0.5, 0, 400, CAST(:acts AS jsonb), CAST(:days AS jsonb))"
            ),
            {
                "u": me.user_id,
                "h": me.home_id,
                "a": today - timedelta(days=3),
                "b": today + timedelta(days=9),
                "acts": '[{"kwh": 6, "amount": 18000}]',
                "days": '{"2026-12-01": {"expected": 10, "actual": 8}, '
                '"2026-12-02": {"expected": 10, "actual": 9}}',
            },
        )
    url = f"/api/v1/internal/homes/{me.home_id}/weekly-summary?week=2026-W47"
    plan = (await client.get(f"{url}&user_id={me.user_id}", headers=KEY)).json()["plan"]
    assert (plan["saved_kwh"], plan["target_kwh"], plan["verdict"]) == (3.0, 6.0, "saving")
    assert plan["days_left"] in (9, 10)  # today counts; ICT may be a day ahead of UTC
    # plans are per person: the housemate's summary, and the home's, have none
    assert (
        "plan" not in (await client.get(f"{url}&user_id={housemate.user_id}", headers=KEY)).json()
    )
    assert "plan" not in (await client.get(url, headers=KEY)).json()


@pytest.mark.parametrize("week", ["2026-47", "x", "2026-W99", "2026-W00"])
async def test_weekly_summary_refuses_a_bad_week(client, week):
    r = await client.get(
        f"/api/v1/internal/homes/{uuid.uuid4()}/weekly-summary?week={week}", headers=KEY
    )
    assert (r.status_code, r.json()["code"]) == (422, "bad_week")


async def test_alert_status_is_the_current_one_or_404(client, make_member):
    me = await make_member("owner")
    async with SessionLocal() as s, s.begin():
        a = await s.scalar(
            text(
                "INSERT INTO public.tb_alert (home_id, kind, severity, ts, dedup_key, payload) "
                "VALUES (:h, 'standby_high', 'info', now(), 'a', '{}') RETURNING id"
            ),
            {"h": me.home_id},
        )
    r = await client.get(f"/api/v1/internal/alerts/{a}/status", headers=KEY)
    assert (r.status_code, r.json()) == (200, {"status": "open"})
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("UPDATE public.tb_alert SET status = 'resolved' WHERE id = :a"), {"a": a}
        )
    assert (await client.get(f"/api/v1/internal/alerts/{a}/status", headers=KEY)).json() == {
        "status": "resolved"
    }
    r = await client.get(f"/api/v1/internal/alerts/{uuid.uuid4()}/status", headers=KEY)
    assert r.status_code == 404


async def test_energy_lists_what_left_about_one_user_in_30_days(client):
    from sqlalchemy import text
    from wattprint_common import outbound

    from app.database import SessionLocal

    async with SessionLocal() as s, s.begin():
        me, other = [
            await s.scalar(
                text(
                    "INSERT INTO public.tb_users (keycloak_sub, email, full_name) "
                    "VALUES (:s, :e, 'Test') RETURNING id"
                ),
                {"s": str(uuid.uuid4()), "e": f"{uuid.uuid4()}@example.com"},
            )
            for _ in range(2)
        ]
    await outbound.record("openrouter", "wappi", ["question"], "daily", user_id=me)
    await outbound.record("openrouter", "wappi", ["question"], user_id=other)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_outbound_log (created_at, user_id, party, purpose, data) "
                "VALUES (now() - interval '31 days', :u, 'old-provider', 'voice', '{x}')"
            ),
            {"u": me},
        )
    r = await client.get(f"/api/v1/internal/energy/outbound?user_id={me}", headers=KEY)
    assert [(x["party"], x["detail"]) for x in r.json()] == [("openrouter", "daily")]
    async with SessionLocal() as s, s.begin():
        sql = "DELETE FROM public.tb_outbound_log WHERE user_id IN (:a, :b)"  # no cascade
        await s.execute(text(sql), {"a": me, "b": other})
        await s.execute(
            text("DELETE FROM public.tb_users WHERE id IN (:a, :b)"), {"a": me, "b": other}
        )
