import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.db.conftest import run_alembic

# tables that stay in energy's database: no key may reach account's users once the databases split
ENERGY = (
    "tb_watch",
    "tb_alert_feedback",
    "tb_savings_plan",
    "tb_suggestion_feedback",
    "tb_outbound_log",
)
QUERY = text(
    "SELECT count(*) FROM pg_constraint WHERE contype = 'f' "
    "AND confrelid = to_regclass('public.tb_users') AND conrelid::regclass::text = ANY(:t)"
)


@pytest.mark.migrations
async def test_the_cross_service_keys_to_users_downgrade_upgrade(throwaway_dsn):
    engine = create_async_engine(throwaway_dsn, isolation_level="AUTOCOMMIT")

    async def keys():
        async with engine.connect() as c:
            return await c.scalar(QUERY, {"t": list(ENERGY)})

    try:
        assert await keys() == 0
        run_alembic(throwaway_dsn, "downgrade", "a6c2d9e4b7f1")
        assert await keys() == 5
        run_alembic(throwaway_dsn, "upgrade", "head")
        assert await keys() == 0
    finally:
        await engine.dispose()
