import asyncio
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from copilot_service.settings import settings

# Copilot's own test database, "copilot_test" on the same server as core's test database. Set before
# copilot_service.database builds its engine; DATABASE_URL stays core's (one process runs both).
settings.database_url = (
    make_url(os.environ.get("TEST_DATABASE_URL") or settings.database_url)
    .set(database="copilot_test")
    .render_as_string(hide_password=False)
)

from copilot_service.database import engine as _engine  # noqa: E402

assert _engine.url.database == make_url(settings.database_url).database, _engine.url
from copilot_service.main import app  # noqa: E402
from copilot_service.services import tool_client  # noqa: E402


async def _ensure_test_database(db_url: str) -> None:
    url = make_url(db_url)
    admin = create_async_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        async with admin.connect() as c:
            if not await c.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}
            ):
                await c.execute(text(f'CREATE DATABASE "{url.database}"'))
            await c.execute(text(f'ALTER DATABASE "{url.database}" SET synchronous_commit = off'))
    finally:
        await admin.dispose()


def pytest_configure(config):
    asyncio.run(_ensure_test_database(settings.database_url))
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=Path(__file__).resolve().parents[1],
        env=os.environ  # the test database only: never the service's real migrate URL or role
        | {"COPILOT_SERVICE_DATABASE_URL": settings.database_url}
        | {"COPILOT_MIGRATE_DATABASE_URL": "", "COPILOT_APP_PASSWORD": ""},
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"migrating the test database failed:\n{proc.stdout}\n{proc.stderr}")


@pytest.fixture(autouse=True)
def configured_runtime(monkeypatch):
    """What main.py's lifespan does, per test."""
    from wattprint_common import runtime

    from copilot_service.database import SessionLocal

    monkeypatch.setattr(runtime, "settings", settings)
    monkeypatch.setattr(runtime, "session_factory", SessionLocal)


@pytest.fixture(autouse=True)
def gateway_trusted(monkeypatch):
    monkeypatch.setattr(settings, "trust_gateway_headers", True)
    monkeypatch.setattr(settings, "gateway_key", "gw-test-key")
    monkeypatch.setattr(settings, "internal_service_key", "svc-key")
    monkeypatch.setattr(settings, "consent_enforced", True)


# What energy's /internal/tools/{name} answers in these tests (one canned result per tool).
CANNED = {
    "compare_periods": {
        "data": {"period": "week", "days": []},
        "detail": "So sánh tuần",
        "tier": "measured",
        "sources": ["meter"],
        "widgets": [{"kind": "compare", "period": "week", "data": []}],
        "links": ["statistics"],
    },
    "propose_plan": {"data": {"actions": []}, "detail": "Kế hoạch", "tier": "estimated"},
    "create_watch": {
        "data": {"saved": True},
        "detail": "Đã lưu cảnh báo",
        "tier": "measured",
    },
}


@pytest.fixture(autouse=True)
def energy(monkeypatch):
    """Energy as copilot sees it (MockTransport): canned results, every request recorded.
    `Fake.down` makes the calls fail."""

    class Fake:
        down = False
        seen: list[httpx.Request] = []

    async def handle(request: httpx.Request) -> httpx.Response:
        if Fake.down:
            raise httpx.ConnectError("down")
        Fake.seen.append(request)
        name = request.url.path.rsplit("/", 1)[-1]
        if name == "scope":
            token = {"token": str(uuid.uuid4()), "expires_at": "2030-01-01T00:00:00Z"}
            return httpx.Response(200, json=token)
        body = json.loads(request.content)
        if name == "compare_periods" and set(body["args"]) - {"period"}:
            return httpx.Response(
                200, json=_out({"error": "invalid call: bad arguments"}, ok=False)
            )
        canned = CANNED.get(name, {"data": {}, "detail": name})
        return httpx.Response(200, json=_out(**canned))

    def _out(data, detail="x", tier="measured", sources=(), widgets=(), links=(), ok=True):
        return {
            "ok": ok,
            "ms": 3,
            "data": data,
            "detail": detail,
            "tier": tier,
            "sources": list(sources),
            "widgets": list(widgets),
            "links": list(links),
            "sql": None,
        }

    Fake.down, Fake.seen = False, []
    monkeypatch.setattr(tool_client, "_transport", httpx.MockTransport(handle))
    tool_client.reset()
    yield Fake
    tool_client.reset()


def gateway_headers(user_id, home_id, role="owner", detail="full", consents=("wappi", "voice")):
    """What Envoy's ext_authz sends on for a member of a home."""
    return {
        "x-gateway-key": settings.gateway_key,
        "x-account-id": str(user_id),
        "x-home-id": str(home_id) if home_id else "none",
        "x-home-role": role,
        "x-home-detail": detail,
        "x-home-demo": "true" if role == "viewer" else "false",
        "x-home-owner": "true" if role == "owner" else "false",
        "x-consents": ",".join(consents) or "none",
        "x-user-roles": "none",
    }


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
async def make_member():
    """Factory: a member of a home (a new one, or `home_id`), as the gateway would name them.
    Users and homes are ids only (their rows live elsewhere); their chats are cleaned up.
    `detail` is the gateway's value."""
    from copilot_service.database import SessionLocal

    users_made: list = []

    async def make(role: str = "owner", home_id=None, consent=("wappi", "voice"), detail="full"):
        user_id, home_id = uuid.uuid4(), home_id or uuid.uuid4()
        users_made.append(user_id)
        return SimpleNamespace(
            headers=gateway_headers(user_id, home_id, role, detail, consent),
            user_id=user_id,
            home_id=home_id,
        )

    yield make
    async with SessionLocal() as s, s.begin():
        for u in users_made:
            await s.execute(text("DELETE FROM ai.ai_conversation WHERE user_id = :u"), {"u": u})
