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
}
WATCH_ID = "0193f000-0000-7000-8000-000000000001"
PLAN_ID = "0193f000-0000-7000-8000-0000000000a1"
ALERT_ID = "0193f000-0000-7000-8000-0000000000b1"
NO_PLAN = "no active plan: the user can start one (device_forecast, then propose_plan)"
# device_forecast's devices: four advice ids over two devices, saves_vnd in a known order
FORECAST = [
    {"name": "Ấm đun", "advice": [{"id": "d1.kettle", "saves_vnd": 30000},
                                  {"id": "d1.standby", "saves_vnd": 5000}]},
    {"name": "Máy giặt", "advice": [{"id": "d2.cold", "saves_vnd": 50000},
                                    {"id": "d2.full", "saves_vnd": 20000}]},
]  # fmt: skip
PLAN_VIEW = {"start_on": "2026-12-18", "end_on": "2027-01-15", "days_measured": 0,
             "target_kwh": 38.2, "target_vnd": 110000}  # fmt: skip


def _plan(fake, name: str, body: dict) -> dict:
    """start_plan / stop_plan / alert_feedback as energy answers them (core tools.py)."""
    args, dry = body["args"], body.get("dry_run", False)
    if name == "alert_feedback":
        if args.get("alert_id") != ALERT_ID:
            return {"data": {"error": "unknown alert_id; call alerts"}, "detail": "x", "ok": False}
        done = "would_record" if dry else "recorded"
        return {"data": {done: True, "alert_id": ALERT_ID, "kind": "standby_high"}, "detail": "x"}
    if name == "start_plan":
        if fake.plan:
            return {"data": {"error": "plan_exists"}, "detail": "x", "ok": False}
        if dry:
            labels = ["Ấm đun: Chỉ đun lượng nước cần dùng"]
            return {"data": {"would_start": True, **PLAN_VIEW, "actions": labels}, "detail": "x"}
        fake.plan = PLAN_ID
        data = {"started": True, "plan_id": PLAN_ID, **PLAN_VIEW, "budget_vnd": 1124000.0}
        return {"data": data, "detail": "x"}
    if not fake.plan or args.get("plan_id", fake.plan) != fake.plan:
        return {"data": {"error": NO_PLAN}, "detail": "x", "ok": False}
    if dry:
        return {"data": {"would_stop": True, "plan_id": fake.plan, **PLAN_VIEW}, "detail": "x"}
    fake.plan = None
    data = {"stopped": True, "discarded": body.get("discard", False), "plan_id": PLAN_ID}
    return {"data": data, "detail": "x"}


def _watch(body: dict) -> dict:
    """create_watch / cancel_watch as energy answers them, dry run or not."""
    args, dry = body["args"], body.get("dry_run", False)
    if "watch_id" in args:  # cancel_watch
        view = {"watch_id": args["watch_id"], "label": "Tiền điện", "condition": "> 1000000.0 vnd",
                "device": "Tủ lạnh"}  # fmt: skip
        return {"data": {("would_cancel" if dry else "cancelled"): True, **view}, "detail": "x"}
    widget = {"kind": "watch", "id": WATCH_ID, "label": args["label"], "op": args["op"],
              "threshold": args["threshold"], "unit": "vnd", "value": 612000.0,
              "ends_at": "2027-01-31T17:00:00Z"}  # fmt: skip
    data = {"watch_id": WATCH_ID, "label": args["label"], "condition": "> 1000000.0 vnd",
            "value_now": 612000.0, "last_day": "2027-01-31", "device": "Tủ lạnh",
            "repeat": args.get("repeat", True)}  # fmt: skip
    return {
        "data": {("would_save" if dry else "saved"): True, **data},
        "detail": "Đặt cảnh báo",
        "widgets": [widget],
        "sql": "SELECT 1" if args["metric"] == "custom" else None,
    }


@pytest.fixture(autouse=True)
def energy(monkeypatch):
    """Energy as copilot sees it (MockTransport): canned results, every request recorded.
    `Fake.down` makes the calls fail."""

    class Fake:
        down = False
        seen: list[httpx.Request] = []
        watch_id = WATCH_ID  # the row create_watch answers with
        prefs = {"notify_anomaly": False, "notify_tier": False, "weekly_summary": False}
        plan: str | None = None  # the running plan's id
        members: dict[str, dict] = {}  # account's /internal/users/{id}/membership, by user id

    async def handle(request: httpx.Request) -> httpx.Response:
        if Fake.down:
            raise httpx.ConnectError("down")
        Fake.seen.append(request)
        name = request.url.path.rsplit("/", 1)[-1]
        if name == "membership":  # account's, a GET
            found = Fake.members.get(request.url.path.split("/")[-2])
            return httpx.Response(200 if found else 404, json=found or {})
        if name == "scope":
            token = {"token": str(uuid.uuid4()), "expires_at": "2030-01-01T00:00:00Z"}
            return httpx.Response(200, json=token)
        body = json.loads(request.content)
        if name == "preferences":  # notification's PATCH /internal/users/{id}/preferences
            previous = dict(Fake.prefs)
            Fake.prefs |= body
            return httpx.Response(200, json={"previous": previous, "preferences": Fake.prefs})
        if name in ("create_watch", "cancel_watch"):
            return httpx.Response(200, json=_out(**_watch(body)))
        if name in ("start_plan", "stop_plan", "alert_feedback"):
            return httpx.Response(200, json=_out(**_plan(Fake, name, body)))
        if name == "device_forecast":
            return httpx.Response(200, json=_out({"devices": FORECAST}))
        if name == "plan_progress":
            note = {"verdict": "saving"} if Fake.plan else {"note": NO_PLAN}
            return httpx.Response(200, json=_out(note))
        if name == "compare_periods" and set(body["args"]) - {"period"}:
            return httpx.Response(
                200, json=_out({"error": "invalid call: bad arguments"}, ok=False)
            )
        canned = CANNED.get(name, {"data": {}, "detail": name})
        return httpx.Response(200, json=_out(**canned))

    def _out(
        data, detail="x", tier="measured", sources=(), widgets=(), links=(), ok=True, sql=None
    ):
        return {
            "ok": ok,
            "ms": 3,
            "data": data,
            "detail": detail,
            "tier": tier,
            "sources": list(sources),
            "widgets": list(widgets),
            "links": list(links),
            "sql": sql,
        }

    Fake.down, Fake.seen, Fake.plan, Fake.members = False, [], None, {}
    Fake.prefs = {"notify_anomaly": False, "notify_tier": False, "weekly_summary": False}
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
