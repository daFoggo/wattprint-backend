import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.db.conftest import run_alembic

# account's and copilot's old copies in energy's database (account and copilot own them now)
LEGACY = {
    "public.tb_users",
    "public.tb_consent",
    "public.tb_home_member",
    "public.tb_home_invite",
    "public.tb_deletion_saga",
    "public.tb_guest_provision",
    "ai.ai_conversation",
    "ai.ai_message",
    "ai.ai_speech",
    "ai.ai_tool_call",
    "public.tb_document",
    "public.tb_chunk",
}
QUERY = text(
    "SELECT schemaname || '.' || tablename FROM pg_tables WHERE schemaname IN ('public', 'ai')"
)


@pytest.mark.migrations
async def test_legacy_account_and_copilot_tables_downgrade_upgrade(throwaway_dsn):
    engine = create_async_engine(throwaway_dsn, isolation_level="AUTOCOMMIT")

    async def legacy() -> set[str]:
        async with engine.connect() as c:
            return LEGACY & set((await c.scalars(QUERY)).all())

    try:
        assert await legacy() == set()
        run_alembic(throwaway_dsn, "downgrade", "a8d3f6b1c4e7")
        assert await legacy() == LEGACY
        run_alembic(throwaway_dsn, "upgrade", "head")
        assert await legacy() == set()
    finally:
        await engine.dispose()
