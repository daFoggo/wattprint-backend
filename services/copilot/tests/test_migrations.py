"""Copilot's revisions on a throwaway database: the actions move into ai.ai_action and back."""

import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from copilot_service.settings import settings

HERE = Path(__file__).resolve().parents[1]
INITIAL = "9d5f3b82c4e7"


def _alembic(dsn: str, *args: str) -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=HERE,
        # the throwaway database only: never the service's real migrate URL or role
        env=os.environ
        | {"COPILOT_SERVICE_DATABASE_URL": dsn}
        | {"COPILOT_MIGRATE_DATABASE_URL": "", "COPILOT_APP_PASSWORD": ""},
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr


@pytest.mark.migrations
async def test_actions_move_to_their_table_and_back():
    base = make_url(settings.database_url)
    name = f"copilot_rt_{uuid.uuid4().hex[:8]}"
    admin = create_async_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    async with admin.connect() as c:
        await c.execute(text(f'CREATE DATABASE "{name}"'))
    dsn = base.set(database=name).render_as_string(False)
    engine = create_async_engine(dsn)
    conv, msg, plain = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    first, second = str(uuid.uuid4()), str(uuid.uuid4())
    actions = [
        {"id": first, "kind": "create_watch", "status": "succeeded", "x": 1},
        {"id": second, "kind": "create_watch", "status": "proposed", "x": 2},
    ]
    try:
        _alembic(dsn, "upgrade", INITIAL)
        async with engine.begin() as c:
            await c.execute(
                text("INSERT INTO ai.ai_conversation (id, home_id, user_id) VALUES (:c, :h, :u)"),
                {"c": conv, "h": uuid.uuid4(), "u": uuid.uuid4()},
            )
            for mid, reply in ((msg, {"text": "a", "actions": actions}), (plain, {"text": "b"})):
                await c.execute(
                    text(
                        "INSERT INTO ai.ai_message (id, conversation_id, role, content, reply) "
                        "VALUES (:m, :c, 'assistant', 'x', CAST(:r AS jsonb))"
                    ),
                    {"m": mid, "c": conv, "r": json.dumps(reply)},
                )
        _alembic(dsn, "upgrade", "head")
        async with engine.connect() as c:
            rows = (
                await c.execute(
                    text(
                        "SELECT id, message_id, ord, kind, status, body "
                        "FROM ai.ai_action ORDER BY ord"
                    )
                )
            ).all()
            replies = dict((await c.execute(text("SELECT id, reply FROM ai.ai_message"))).all())
        assert [(str(r.id), r.message_id, r.ord, r.kind, r.status) for r in rows] == [
            (first, msg, 0, "create_watch", "succeeded"),
            (second, msg, 1, "create_watch", "proposed"),
        ]
        assert [r.body for r in rows] == actions
        assert replies == {msg: {"text": "a"}, plain: {"text": "b"}}  # moved, not copied

        _alembic(dsn, "downgrade", INITIAL)
        async with engine.connect() as c:
            replies = dict((await c.execute(text("SELECT id, reply FROM ai.ai_message"))).all())
            gone = await c.scalar(text("SELECT to_regclass('ai.ai_action')"))
        assert replies == {msg: {"text": "a", "actions": actions}, plain: {"text": "b"}}
        assert gone is None
    finally:
        await engine.dispose()
        async with admin.connect() as c:
            await c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        await admin.dispose()
