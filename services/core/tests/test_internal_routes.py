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


async def _grant(user_id, granted=True, version=None):
    from wattprint_common.outbound import CONSENT_VERSION

    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_consent (user_id, purpose, granted, version) "
                "VALUES (:u, 'email', :g, :v)"
            ),
            {"u": user_id, "g": granted, "v": version or CONSENT_VERSION},
        )


@pytest.mark.parametrize(
    "path",
    [
        "/homes/{h}/recipients",
        "/users/{u}/recipient",
        "/homes/{h}/weekly-summary?week=2026-W47",
        "/alerts/{a}/status",
    ],
)
async def test_internal_routes_refuse_without_the_service_key(client, path):
    path = path.format(h=uuid.uuid4(), u=uuid.uuid4(), a=uuid.uuid4())
    for headers in ({}, {"X-Service-Key": "wrong"}):
        r = await client.get(f"/api/v1/internal{path}", headers=headers)
        assert (r.status_code, r.json()["code"]) == (403, "service_key_invalid")


async def test_recipients_lists_every_member_with_consent_and_activity(
    client, make_member, monkeypatch
):
    monkeypatch.setattr(settings, "consent_enforced", True)
    owner = await make_member("owner", consent=("email",))
    viewer = await make_member("viewer", home_id=owner.home_id, consent=())
    withdrew = await make_member("member", home_id=owner.home_id, consent=("email",))
    await _grant(withdrew.user_id, granted=False)
    r = await client.get(f"/api/v1/internal/homes/{owner.home_id}/recipients", headers=KEY)
    assert r.status_code == 200
    got = {m["user_id"]: m for m in r.json()["members"]}
    assert set(got) == {str(m.user_id) for m in (owner, viewer, withdrew)}
    assert set(got[str(owner.user_id)]) == {
        "user_id", "email", "role", "detail", "email_consent", "active"
    }  # fmt: skip
    assert got[str(owner.user_id)]["role"] == "owner"
    assert got[str(owner.user_id)]["email_consent"] is True
    assert got[str(owner.user_id)]["active"] is True
    assert got[str(viewer.user_id)]["email_consent"] is False
    assert got[str(withdrew.user_id)]["email_consent"] is False


async def test_recipients_of_an_unknown_home_is_empty(client):
    r = await client.get(f"/api/v1/internal/homes/{uuid.uuid4()}/recipients", headers=KEY)
    assert (r.status_code, r.json()) == (200, {"members": []})


async def test_an_old_consent_version_is_not_consent(client, make_member, monkeypatch):
    monkeypatch.setattr(settings, "consent_enforced", True)
    me = await make_member("owner", consent=())
    await _grant(me.user_id, version="1999-01-01")
    r = await client.get(f"/api/v1/internal/users/{me.user_id}/recipient", headers=KEY)
    assert r.json()["email_consent"] is False


async def test_recipient_has_the_home_and_404s_for_an_unknown_user(
    client, make_member, monkeypatch
):
    monkeypatch.setattr(settings, "consent_enforced", True)
    me = await make_member("owner", consent=("email",), name="Nhà Lan")
    r = await client.get(f"/api/v1/internal/users/{me.user_id}/recipient", headers=KEY)
    body = r.json()
    assert r.status_code == 200
    assert body["user_id"] == str(me.user_id) and body["email"]
    assert (body["active"], body["role"], body["email_consent"]) == (True, "owner", True)
    assert (body["home_id"], body["home_name"]) == (str(me.home_id), "Nhà Lan")
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("DELETE FROM public.tb_home_member WHERE user_id = :u"), {"u": me.user_id}
        )
    body = (await client.get(f"/api/v1/internal/users/{me.user_id}/recipient", headers=KEY)).json()
    assert (body["role"], body["home_id"], body["home_name"]) == (None, None, None)
    r = await client.get(f"/api/v1/internal/users/{uuid.uuid4()}/recipient", headers=KEY)
    assert r.status_code == 404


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
