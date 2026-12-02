import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import settings

# Skipped when NOTIFICATION_DATABASE_URL is unset (CI and the compose api container set it).
if not settings.notification_database_url:
    collect_ignore_glob = ["test_*.py"]


@pytest.fixture(autouse=True)
async def clean_notification_db():
    """The database is test-only and shared by runs: every test starts empty."""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(settings.notification_database_url)
    async with engine.begin() as c:
        await c.execute(
            text(
                "TRUNCATE tb_notification, tb_preference, tb_processed_message, "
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
    from app.services.notification.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
