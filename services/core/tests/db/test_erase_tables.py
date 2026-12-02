import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.db.conftest import run_alembic

QUERY = text(
    "SELECT count(*) FROM pg_tables WHERE schemaname = 'public' "
    "AND tablename IN ('tb_erased_home', 'tb_idempotency')"
)


@pytest.mark.migrations
async def test_the_erase_tables_downgrade_upgrade(throwaway_dsn):
    engine = create_async_engine(throwaway_dsn, isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as c:
            assert await c.scalar(QUERY) == 2
        run_alembic(throwaway_dsn, "downgrade", "c5d1e8f3a7b4")
        async with engine.connect() as c:
            assert await c.scalar(QUERY) == 0
        run_alembic(throwaway_dsn, "upgrade", "head")
        async with engine.connect() as c:
            assert await c.scalar(QUERY) == 2
    finally:
        await engine.dispose()
