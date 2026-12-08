import uuid
from datetime import UTC, datetime

from sqlalchemy import text

from scripts import seed_alerts_demo as seed

NOW = datetime(2026, 12, 9, 12, tzinfo=UTC)


def test_rows_are_deterministic_labelled_and_valid():
    home = uuid.uuid4()
    rows = seed.build_rows(home, 200, NOW)
    assert rows == seed.build_rows(home, 200, NOW)
    assert len({r["dedup_key"] for r in rows}) == 200
    assert all(r["dedup_key"].startswith("sim:") for r in rows)
    assert all(r["status"] == "resolved" and r["resolved_at"] for r in rows)
    assert {r["kind"] for r in rows} <= set(seed.KINDS)


async def test_seed_twice_does_not_double_and_purge_removes(make_member):
    from app.database import SessionLocal

    me = await make_member()
    count = text(
        "SELECT count(*) FROM public.tb_alert WHERE home_id = :h AND dedup_key LIKE 'sim:%'"
    )
    async with SessionLocal() as s, s.begin():
        assert await seed.seed(s, me.home_id, 210, NOW) == 210
    async with SessionLocal() as s, s.begin():
        assert await seed.seed(s, me.home_id, 210, NOW) == 0
        assert await s.scalar(count, {"h": me.home_id}) == 210
    async with SessionLocal() as s, s.begin():
        assert await seed.purge(s, me.home_id) == 210
        assert await s.scalar(count, {"h": me.home_id}) == 0
