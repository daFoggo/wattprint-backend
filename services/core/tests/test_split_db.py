"""split_db copies account's and copilot's rows into fresh databases, once."""

import asyncio
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings
from scripts.seed_demo_homes import seed_members
from scripts.split_db import split

SERVICES = Path(__file__).resolve().parents[2]


def _url(database: str) -> str:
    return make_url(settings.database_url).set(database=database).render_as_string(False)


async def _sql(url: str, statement: str, **params):
    engine = create_async_engine(url)
    try:
        async with engine.begin() as c:
            result = await c.execute(text(statement), params)
            return result.scalar() if result.returns_rows else None
    finally:
        await engine.dispose()


@pytest.fixture
async def targets():
    admin = create_async_engine(_url("postgres"), isolation_level="AUTOCOMMIT")
    made = []
    try:
        for service, env in (
            ("account", "ACCOUNT_DATABASE_URL"),
            ("copilot", "COPILOT_SERVICE_DATABASE_URL"),
        ):
            name = f"split_{service}_{uuid.uuid4().hex[:8]}"
            async with admin.connect() as c:
                await c.execute(text(f'CREATE DATABASE "{name}"'))
            made.append(name)
            proc = await asyncio.to_thread(
                subprocess.run,
                [sys.executable, "-m", "alembic", "upgrade", "head"],
                cwd=SERVICES / service,
                env=os.environ | {env: _url(name)},
                capture_output=True,
                text=True,
            )
            assert proc.returncode == 0, proc.stderr
        yield [_url(n) for n in made]
    finally:
        async with admin.connect() as c:
            for name in made:
                await c.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
        await admin.dispose()


async def test_copies_once_and_check_writes_nothing(targets, capsys):
    source = settings.database_url
    account, copilot = targets
    # the shared test database keeps what earlier tests left unsent
    await _sql(source, "DELETE FROM public.tb_outbox WHERE published_at IS NULL")
    email = f"split-{uuid.uuid4().hex[:8]}@example.com"
    user = await _sql(
        source, "INSERT INTO public.tb_users (email) VALUES (:e) RETURNING id", e=email
    )
    home = await _sql(source, "INSERT INTO public.tb_home (name) VALUES ('split') RETURNING id")
    await _sql(
        source,
        "INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u)",
        h=home,
        u=user,
    )
    doc = await _sql(
        source,
        "INSERT INTO public.tb_document (title, doc_type) VALUES ('split', 'guide') RETURNING id",
    )
    await _sql(
        source,
        "INSERT INTO public.tb_chunk (document_id, ord, body, embedding, embedding_model) "
        "VALUES (:d, 0, E'điện\\tnăng\\nmới \\\\ N', CAST(:v AS vector), 'm')",
        d=doc,
        v=str([0.5] * 1024),
    )
    users = "SELECT count(*) FROM public.tb_users WHERE email = :e"
    try:
        assert await split(source, account, copilot, apply=False) == 0
        assert await _sql(account, "SELECT count(*) FROM public.tb_users") == 0

        assert await split(source, account, copilot, apply=True) == 0, capsys.readouterr().out
        assert await _sql(account, users, e=email) == 1
        chats = "SELECT count(*) FROM ai.ai_conversation WHERE user_id = :u"
        assert await _sql(copilot, chats, u=user) == 1
        chunk = "SELECT body || '|' || (tsv @@ to_tsquery('simple', 'dien'))::text FROM tb_chunk "
        assert await _sql(copilot, chunk + "WHERE document_id = :d", d=doc) == (
            "điện\tnăng\nmới \\ N|true"
        )

        assert await split(source, account, copilot, apply=True) == 1  # the targets have rows
        assert "already has rows" in capsys.readouterr().out
        assert await split(source, source, copilot, apply=True) == 1
    finally:
        await _sql(source, "DELETE FROM public.tb_document WHERE id = :d", d=doc)
        await _sql(source, "DELETE FROM ai.ai_conversation WHERE user_id = :u", u=user)
        await _sql(source, "DELETE FROM public.tb_home WHERE id = :h", h=home)
        await _sql(source, "DELETE FROM public.tb_users WHERE id = :u", u=user)


async def test_unsent_events_stop_the_copy(targets, capsys):
    source = settings.database_url
    row = await _sql(
        source,
        "INSERT INTO public.tb_outbox (routing_key, payload) "
        "VALUES ('account.member.removed', '{}') RETURNING id",
    )
    try:
        assert await split(source, *targets, apply=True) == 1
        assert "not published" in capsys.readouterr().out
        assert await _sql(targets[0], "SELECT count(*) FROM public.tb_users") == 0
    finally:
        await _sql(source, "DELETE FROM public.tb_outbox WHERE id = :i", i=row)


async def test_seed_puts_members_in_account_s_database(targets, monkeypatch):
    account = targets[0]
    monkeypatch.setenv("ACCOUNT_DATABASE_URL", account)
    email = f"seed-{uuid.uuid4().hex[:8]}@example.com"
    await seed_members(uuid.uuid4(), 2, [({"email": email, "name": "Seed"}, "owner")], [], {})
    members = (
        "SELECT count(*) FROM public.tb_home_member m JOIN public.tb_users u "
        "ON u.id = m.user_id WHERE u.email = :e"
    )
    assert await _sql(account, members, e=email) == 1
    assert await _sql(settings.database_url, members, e=email) == 0
