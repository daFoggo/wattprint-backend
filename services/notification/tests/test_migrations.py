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

from notification_service.settings import settings

HERE = Path(__file__).resolve().parents[1]


def _alembic(dsn: str, *args: str, **env: str) -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", *args],
        cwd=HERE,
        env={
            **os.environ,
            "NOTIFICATION_DATABASE_URL": dsn,
            # explicit, so a container's real migrate URL or role never reaches a test run
            "NOTIFICATION_MIGRATE_DATABASE_URL": dsn,
            "NOTIFICATION_APP_PASSWORD": "",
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
async def test_notification_downgrade_upgrade_round_trip():
    base = make_url(settings.notification_database_url)
    name = f"notification_rt_{uuid.uuid4().hex[:8]}"
    admin = create_async_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    async with admin.connect() as c:
        await c.execute(text(f'CREATE DATABASE "{name}"'))
    dsn = base.set(database=name).render_as_string(False)
    engine = create_async_engine(dsn)
    try:
        _alembic(dsn, "upgrade", "head")
        before = await _tables(engine)
        assert {"tb_notification", "tb_preference", "tb_device_token"} <= before
        _alembic(dsn, "downgrade", "base")
        assert await _tables(engine) == set()
        _alembic(dsn, "upgrade", "head")
        assert await _tables(engine) == before
    finally:
        await engine.dispose()
        async with admin.connect() as c:
            await c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        await admin.dispose()


@pytest.mark.migrations
async def test_runtime_role_writes_rows_but_cannot_change_the_schema():
    base = make_url(settings.notification_database_url)
    name = f"notification_role_{uuid.uuid4().hex[:8]}"
    admin = create_async_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    async with admin.connect() as c:
        await c.execute(text(f'CREATE DATABASE "{name}"'))
    owner = base.set(database=name).render_as_string(False)
    role = f"notification_rt_{name[-8:]}"  # the server also hosts the real notification_app
    login = base.set(database=name, username=role, password="app-pw")
    app = login.render_as_string(False)
    engine = create_async_engine(app)
    try:
        _alembic(
            owner, "upgrade", "head", NOTIFICATION_APP_PASSWORD="app-pw", NOTIFICATION_APP_ROLE=role
        )
        _alembic(
            owner, "upgrade", "head", NOTIFICATION_APP_PASSWORD="app-pw", NOTIFICATION_APP_ROLE=role
        )  # idempotent
        async with engine.begin() as c:
            await c.execute(text("SELECT count(*) FROM tb_notification"))
            await c.execute(text("SELECT count(*) FROM tb_device_token"))
            await c.execute(text("DELETE FROM tb_preference"))
        for sql in ("CREATE TABLE zz (a int)", "SELECT 1 FROM alembic_version"):
            with pytest.raises(ProgrammingError):
                async with engine.begin() as c:
                    await c.execute(text(sql))
    finally:
        await engine.dispose()
        async with admin.connect() as c:
            await c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
            await c.execute(text(f'DROP ROLE IF EXISTS "{role}"'))
        await admin.dispose()


@pytest.mark.migrations
async def test_mail_sent_before_push_keeps_its_text_in_the_list():
    base = make_url(settings.notification_database_url)
    name = f"notification_fill_{uuid.uuid4().hex[:8]}"
    admin = create_async_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    async with admin.connect() as c:
        await c.execute(text(f'CREATE DATABASE "{name}"'))
    dsn = base.set(database=name).render_as_string(False)
    engine = create_async_engine(dsn)
    try:
        _alembic(dsn, "upgrade", "3b7e1f9a5c20")
        async with engine.begin() as c:
            await c.execute(
                text(
                    "INSERT INTO tb_notification (kind, channel, target, user_id, ref, payload) "
                    "VALUES ('alert', 'email', 'user:a', gen_random_uuid(), 'r', "
                    "jsonb_build_object('subject', 'WattPrint: Tiêu đề', 'body', "
                    "E'Nội dung.\\n\\nXem và đánh giá trên WattPrint: http://x/dashboard\\n'))"
                )
            )
        _alembic(dsn, "upgrade", "head")
        async with engine.connect() as c:
            row = (await c.execute(text("SELECT title, body, read_at FROM tb_notification"))).one()
        assert (row.title, row.body) == ("Tiêu đề", "Nội dung.")
        assert row.read_at is not None
    finally:
        await engine.dispose()
        async with admin.connect() as c:
            await c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        await admin.dispose()
