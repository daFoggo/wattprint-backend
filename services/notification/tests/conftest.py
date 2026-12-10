import asyncio
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine
from wattprint_common import runtime

# The service's own test database "<db>_test", set before its engine is built (the CI and compose
# api container set NOTIFICATION_DATABASE_URL; without it the tests are skipped).
_url = os.environ.get("NOTIFICATION_DATABASE_URL", "")
if _url and not make_url(_url).database.endswith("_test"):
    _url = make_url(_url).set(database=f"{make_url(_url).database}_test").render_as_string(False)
    os.environ["NOTIFICATION_DATABASE_URL"] = _url

from notification_service.settings import settings  # noqa: E402

if not settings.notification_database_url:
    collect_ignore_glob = ["test_*.py"]


async def _ensure_database(db_url: str) -> None:
    url = make_url(db_url)
    admin = create_async_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        async with admin.connect() as c:
            if not await c.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}
            ):
                await c.execute(text(f'CREATE DATABASE "{url.database}"'))
    finally:
        await admin.dispose()


def pytest_configure(config):
    if not settings.notification_database_url:
        return
    asyncio.run(_ensure_database(settings.notification_database_url))
    here = Path(__file__).resolve().parents[1]
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", "upgrade", "head"],
        cwd=here,
        env=os.environ | {"NOTIFICATION_MIGRATE_DATABASE_URL": "", "NOTIFICATION_APP_PASSWORD": ""},
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"migrating the notification test database failed: {proc.stderr}")


@pytest.fixture(autouse=True)
def configured_runtime(monkeypatch):
    """What main.py's lifespan does, per test, so other tests in the same run are untouched."""
    from notification_service.database import SessionLocal

    monkeypatch.setattr(runtime, "settings", settings)
    monkeypatch.setattr(runtime, "session_factory", SessionLocal)


@pytest.fixture(autouse=True)
async def clean_notification_db():
    """The database is test-only and shared by runs: every test starts empty."""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(settings.notification_database_url)
    async with engine.begin() as c:
        await c.execute(
            text(
                "TRUNCATE tb_device_token, tb_notification, tb_preference, tb_processed_message, "
                "tb_outbound_log, tb_idempotency CASCADE"
            )
        )
    await engine.dispose()


@pytest.fixture(autouse=True)
def gateway(monkeypatch):
    monkeypatch.setattr(settings, "trust_gateway_headers", True)
    monkeypatch.setattr(settings, "gateway_key", "test-gateway-key")


@pytest.fixture
def as_user():
    """Headers Envoy would send for a new account."""

    def make(user_id: uuid.UUID | None = None) -> dict[str, str]:
        return {
            "X-Gateway-Key": "test-gateway-key",
            "X-Account-Id": str(user_id or uuid.uuid4()),
        }

    return make


@pytest.fixture
async def client():
    from notification_service.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
