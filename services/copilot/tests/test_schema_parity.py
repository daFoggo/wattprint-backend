"""The copilot tree builds what core's tree built, minus the keys into energy and account."""

import asyncio
import os
import subprocess
import sys
import uuid
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from copilot_service.settings import settings

TABLES = (
    "ai_conversation ai_message ai_speech ai_tool_call tb_document tb_chunk tb_outbound_log "
    "tb_outbox tb_processed_message tb_idempotency"
).split()
QUERIES = (
    "SELECT table_schema, table_name, column_name, udt_name, character_maximum_length, "
    "is_nullable, column_default, generation_expression FROM information_schema.columns "
    "WHERE table_name = ANY(:t)",
    "SELECT r.relname, c.conname, pg_get_constraintdef(c.oid) FROM pg_constraint c "
    "JOIN pg_class r ON r.oid = c.conrelid WHERE r.relname = ANY(:t) AND c.contype <> 'n' "
    "AND pg_get_constraintdef(c.oid) !~ 'REFERENCES tb_(home|users)[(]'",
    "SELECT schemaname, tablename, indexname, indexdef FROM pg_indexes WHERE tablename = ANY(:t)",
)


async def _shape(url) -> list[set]:
    engine = create_async_engine(url)
    try:
        async with engine.connect() as c:
            return [{tuple(r) for r in await c.execute(text(q), {"t": TABLES})} for q in QUERIES]
    finally:
        await engine.dispose()


async def test_the_copilot_tree_matches_core():
    base = make_url(settings.database_url)
    fresh = base.set(database=f"copilot_parity_{uuid.uuid4().hex[:8]}")
    admin = create_async_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    async with admin.connect() as c:
        await c.execute(text(f'CREATE DATABASE "{fresh.database}"'))
    try:
        env = os.environ | {
            "COPILOT_SERVICE_DATABASE_URL": fresh.render_as_string(hide_password=False)
        }
        run = lambda *a: subprocess.run(  # noqa: E731
            [sys.executable, "-m", "alembic", *a],
            cwd=Path(__file__).resolve().parents[1],
            env=env,
            capture_output=True,
            text=True,
        )
        for step in (("upgrade", "head"), ("downgrade", "base"), ("upgrade", "head")):
            proc = await asyncio.to_thread(run, *step)
            assert proc.returncode == 0, proc.stderr
        want, got = await _shape(base), await _shape(fresh)
        assert all(want)
        for expected, built in zip(want, got, strict=True):
            assert built == expected
    finally:
        async with admin.connect() as c:
            await c.execute(text(f'DROP DATABASE "{fresh.database}" WITH (FORCE)'))
        await admin.dispose()
