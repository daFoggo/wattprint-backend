import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import create_async_engine

from account_service.settings import settings

HERE = Path(__file__).resolve().parents[1]


def _alembic(dsn: str, *args: str, **env: str) -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", *args],
        cwd=HERE,
        env={
            **os.environ,
            "ACCOUNT_DATABASE_URL": dsn,
            "ACCOUNT_MIGRATE_DATABASE_URL": dsn,
            "ACCOUNT_APP_PASSWORD": "",
            **env,
        },
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr


async def _tables(engine) -> set[str]:
    async with engine.connect() as c:
        rows = await c.execute(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'"))
        return {r[0] for r in rows} - {"alembic_version"}


@pytest.mark.migrations
async def test_account_codes_audit_downgrade_upgrade_round_trip():
    base = make_url(settings.database_url)
    name = f"account_rt_{uuid.uuid4().hex[:8]}"
    admin = create_async_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    async with admin.connect() as c:
        await c.execute(text(f'CREATE DATABASE "{name}"'))
    dsn = base.set(database=name).render_as_string(False)
    engine = create_async_engine(dsn)
    try:
        _alembic(dsn, "upgrade", "head")
        before = await _tables(engine)
        assert {"tb_account_codes", "tb_account_audit", "tb_users"} <= before
        _alembic(dsn, "downgrade", "a1d4f7c92e50")
        after_down = await _tables(engine)
        assert "tb_account_codes" not in after_down
        assert "tb_account_audit" not in after_down
        _alembic(dsn, "upgrade", "head")
        assert await _tables(engine) == before
    finally:
        await engine.dispose()
        async with admin.connect() as c:
            await c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        await admin.dispose()


@pytest.mark.migrations
async def test_account_runtime_role_accesses_codes_and_audit():
    base = make_url(settings.database_url)
    name = f"account_role_{uuid.uuid4().hex[:8]}"
    admin = create_async_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    async with admin.connect() as c:
        await c.execute(text(f'CREATE DATABASE "{name}"'))
    owner = base.set(database=name).render_as_string(False)
    role = f"account_rt_{name[-8:]}"
    app_dsn = base.set(database=name, username=role, password="app-pw").render_as_string(False)
    engine = create_async_engine(app_dsn)
    try:
        _alembic(owner, "upgrade", "head", ACCOUNT_APP_PASSWORD="app-pw", ACCOUNT_APP_ROLE=role)
        async with engine.begin() as c:
            await c.execute(text("SELECT count(*) FROM public.tb_account_codes"))
            await c.execute(text("SELECT count(*) FROM public.tb_account_audit"))
        with pytest.raises(ProgrammingError):
            async with engine.begin() as c:
                await c.execute(text("CREATE TABLE zz (a int)"))
    finally:
        await engine.dispose()
        async with admin.connect() as c:
            await c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
            await c.execute(text(f'DROP ROLE IF EXISTS "{role}"'))
        await admin.dispose()
