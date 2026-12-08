"""Simulated alerts for one home, so the alert list has more than a page to show (Web D15).

SIMULATED DATA: every row has a `dedup_key` starting with `sim:` (e.g. `sim:tier_near:0007`), the
natural key. Re-running adds only the keys that are missing, so the count never doubles; `--purge`
deletes exactly those rows. No device is created or referenced: the three kinds used need none.
Rows are marked notified, so the mail sender never picks them up. All rows are `resolved`: the
detectors resolve any open or acknowledged alert of their kinds that they no longer find.

    docker compose exec -T api python -m scripts.seed_alerts_demo [--home <uuid>] [--count 240]
    docker compose exec -T api python -m scripts.seed_alerts_demo --purge [--home <uuid>]

Without `--home` it uses the demo home "REFIT House 5".
"""

import argparse
import asyncio
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select, text

PREFIX = "sim:"
DEFAULT_HOME_NAME = "REFIT House 5"
KINDS = ("standby_high", "tier_near", "usage_anomaly")
# Always resolved: the detectors resolve every open/acknowledged alert of their kind that is not in
# the current findings (any key, `sim:` too), so such rows would not stay what was seeded.
STATUS = "resolved"


def build_rows(home_id: uuid.UUID, count: int, now: datetime) -> list[dict]:
    """`count` alert rows, newest first, one per 4 hours back from `now`; same input, same rows."""
    rows = []
    for i in range(count):
        kind = KINDS[i % len(KINDS)]
        ts = now - timedelta(hours=4 * (i + 1))
        if kind == "standby_high":
            payload = {"nights": 2 + i % 5, "usual_w": 90 + i % 30, "recent_w": 300 + i % 120}
            severity = "info"
        elif kind == "tier_near":
            payload = {
                "days": 1 + i % 4,
                "tier_no": 2 + i % 3,
                "from_kwh": 100.0 * (1 + i % 3),
                "price_per_kwh": 2300.0 + 100 * (i % 6),
            }
            severity = "info"
        else:
            expected = 3.0 + (i % 7) * 0.5
            excess = 1.5 + (i % 5)
            payload = {
                "hours": 2 + i % 4,
                "start": ts.isoformat(),
                "actual_kwh": expected + excess,
                "excess_kwh": excess,
                "excess_vnd": round(excess * 2500, 0),
                "weather_kwh": 0.1,
                "expected_kwh": expected,
                "activity_ratio": 0.5 + (i % 5) / 10,
            }
            severity = "warning"
        rows.append(
            {
                "id": uuid.uuid5(home_id, f"{PREFIX}{kind}:{i:04d}"),
                "home_id": home_id,
                "kind": kind,
                "severity": severity,
                "ts": ts,
                "payload": payload,
                "status": STATUS,
                "dedup_key": f"{PREFIX}{kind}:{i:04d}",
                "resolved_at": ts + timedelta(hours=2),
                "notified_at": ts,
            }
        )
    return rows


async def seed(s, home_id: uuid.UUID, count: int, now: datetime | None = None) -> int:
    """Insert the simulated alerts whose key is not there yet; returns how many were added."""
    from app.modules.insight.models import Alert

    rows = build_rows(home_id, count, now or datetime.now(UTC))
    have = set(
        await s.scalars(
            select(Alert.dedup_key).where(
                Alert.home_id == home_id, Alert.dedup_key.like(f"{PREFIX}%")
            )
        )
    )
    new = [r for r in rows if r["dedup_key"] not in have]
    s.add_all(Alert(**r) for r in new)
    await s.flush()
    return len(new)


async def purge(s, home_id: uuid.UUID) -> int:
    from app.modules.insight.models import Alert

    done = await s.execute(
        delete(Alert).where(Alert.home_id == home_id, Alert.dedup_key.like(f"{PREFIX}%"))
    )
    return done.rowcount


async def main(home: str | None, count: int, do_purge: bool) -> None:
    import app.models  # noqa: F401  (registers every table, so the alert's FKs resolve)
    from app.database import SessionLocal

    async with SessionLocal() as s, s.begin():
        if home is None:
            home_id = await s.scalar(
                text("SELECT id FROM public.tb_home WHERE name = :n"), {"n": DEFAULT_HOME_NAME}
            )
            if home_id is None:
                raise SystemExit(f"no home named {DEFAULT_HOME_NAME!r}: pass --home <uuid>")
        else:
            home_id = uuid.UUID(home)
        if do_purge:
            print(f"purged {await purge(s, home_id)} simulated alert(s) of {home_id}")
        else:
            added = await seed(s, home_id, count)
            total = await s.scalar(
                text(
                    "SELECT count(*) FROM public.tb_alert "
                    "WHERE home_id = :h AND dedup_key LIKE 'sim:%'"
                ),
                {"h": home_id},
            )
            print(f"added {added}; {total} simulated alert(s) in {home_id}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--home", help="home uuid (default: the demo home)")
    ap.add_argument("--count", type=int, default=240)
    ap.add_argument("--purge", action="store_true", help="delete the simulated alerts")
    a = ap.parse_args()
    asyncio.run(main(a.home, a.count, a.purge))
