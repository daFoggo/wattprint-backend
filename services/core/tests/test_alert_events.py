import json
from datetime import UTC, datetime

import pytest
from sqlalchemy import text

from app.database import SessionLocal
from app.modules.insight.services import detectors
from app.modules.insight.services.detectors import Finding

NOW = datetime(2026, 12, 2, 3, 0, tzinfo=UTC)


async def _events(home_id) -> list[dict]:
    async with SessionLocal() as s:
        rows = await s.scalars(
            text(
                "SELECT payload::text FROM public.tb_outbox "
                "WHERE routing_key = 'energy.alert.opened' "
                "AND payload->>'home_id' = :h ORDER BY created_at"
            ),
            {"h": str(home_id)},
        )
        return [json.loads(r) for r in rows]


async def _raise(home_id, severity, kind="standby_high", key="k", device_id=None, excess=0):
    async with SessionLocal() as s, s.begin():
        await detectors._upsert(
            s,
            home_id,
            Finding(kind, key, severity, {"excess_vnd": excess, "nights": 3}, device_id),
            NOW,
        )


async def test_info_then_warning_emits_one_event_at_the_raise(make_member):
    home = (await make_member("owner")).home_id
    await _raise(home, "info")
    assert await _events(home) == []
    await _raise(home, "warning", excess=10)
    await _raise(home, "warning", excess=20)
    await _raise(home, "critical", excess=30)
    (ev,) = await _events(home)
    assert (ev["home_id"], ev["kind"], ev["severity"]) == (str(home), "standby_high", "warning")
    assert (ev["dedup_key"], ev["device_name"], ev["watch_owner_id"]) == ("k", None, None)
    assert ev["payload"]["nights"] == 3 and ev["event_id"] and ev["alert_id"] and ev["ts"]
    async with SessionLocal() as s:
        assert await s.scalar(
            text("SELECT notified_at IS NOT NULL FROM public.tb_alert WHERE home_id = :h"),
            {"h": home},
        )


async def test_a_warning_twice_emits_once(make_member):
    home = (await make_member("owner")).home_id
    await _raise(home, "warning")
    await _raise(home, "warning")
    assert len(await _events(home)) == 1


async def test_tier_near_emits_even_as_info_and_info_alone_never(make_member):
    home = (await make_member("owner")).home_id
    await _raise(home, "info", kind="tier_near", key="tier")
    await _raise(home, "info", kind="usage_anomaly", key="usage")
    assert [e["kind"] for e in await _events(home)] == ["tier_near"]


async def test_the_event_names_the_device(make_member):
    home = (await make_member("owner")).home_id
    async with SessionLocal() as s, s.begin():
        device = await s.scalar(
            text(
                "INSERT INTO public.tb_device (home_id, device_type_code, name, origin) "
                "VALUES (:h, 'fridge', 'Tủ lạnh', 'manual') RETURNING id"
            ),
            {"h": home},
        )
    await _raise(home, "warning", kind="device_anomaly", device_id=device)
    assert (await _events(home))[0]["device_name"] == "Tủ lạnh"


async def test_a_watch_alert_carries_its_owner(make_member):
    from app.modules.insight.models import Watch
    from app.modules.insight.services import watches

    me = await make_member("owner")
    async with SessionLocal() as s, s.begin():
        w = Watch(
            user_id=me.user_id, home_id=me.home_id, metric="today_kwh", label="Điện", op="gt",
            threshold=1, every_s=600, ends_at=NOW.replace(year=2027),
        )  # fmt: skip
        s.add(w)
        await s.flush()
        await watches._alert(s, w, "watch_hit", NOW)
        await watches._alert(s, w, "watch_hit", NOW)  # a re-run does nothing
    (ev,) = await _events(me.home_id)
    assert ev["watch_owner_id"] == str(me.user_id) and ev["kind"] == "watch_hit"
    assert ev["payload"]["metric"] == "today_kwh"  # copilot reacts to the money metrics only
    assert ev["dedup_key"].startswith("watch:")


async def test_the_alert_and_its_event_commit_together(make_member):
    home = (await make_member("owner")).home_id
    with pytest.raises(RuntimeError):
        async with SessionLocal() as s, s.begin():
            await detectors._upsert(
                s, home, Finding("standby_high", "k", "warning", {"nights": 3}), NOW
            )
            raise RuntimeError
    assert await _events(home) == []
