import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.db.conftest import run_alembic

QUERY = text(
    "SELECT count(*) FROM pg_tables "
    "WHERE schemaname = 'public' AND tablename = 'tb_guest_provision'"
)


@pytest.mark.migrations
async def test_the_guest_provision_table_downgrade_upgrade(throwaway_dsn):
    engine = create_async_engine(throwaway_dsn, isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as c:
            assert await c.scalar(QUERY) == 1
        run_alembic(throwaway_dsn, "downgrade", "e8b4a6d2f1c9")
        async with engine.connect() as c:
            assert await c.scalar(QUERY) == 0
        run_alembic(throwaway_dsn, "upgrade", "head")
        async with engine.connect() as c:
            assert await c.scalar(QUERY) == 1
    finally:
        await engine.dispose()
