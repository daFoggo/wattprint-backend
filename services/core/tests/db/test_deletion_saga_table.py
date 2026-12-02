import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.db.conftest import run_alembic

QUERY = text(
    "SELECT count(*) FROM pg_tables WHERE schemaname = 'public' AND tablename = 'tb_deletion_saga'"
)


@pytest.mark.migrations
async def test_the_deletion_saga_table_downgrade_upgrade(throwaway_dsn):
    engine = create_async_engine(throwaway_dsn, isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as c:
            assert await c.scalar(QUERY) == 1
        run_alembic(throwaway_dsn, "downgrade", "d2a7f4c8e1b3")
        async with engine.connect() as c:
            assert await c.scalar(QUERY) == 0
        run_alembic(throwaway_dsn, "upgrade", "head")
        async with engine.connect() as c:
            assert await c.scalar(QUERY) == 1
    finally:
        await engine.dispose()
