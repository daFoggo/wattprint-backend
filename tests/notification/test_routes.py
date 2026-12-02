import socket
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.modules.notification.database import SessionLocal, get_session
from app.services.notification.main import app

PREFS = "/api/v1/users/me/preferences"
DEFAULTS = {"notify_anomaly": False, "notify_tier": False, "weekly_summary": False}


async def test_preferences_default_then_saved_per_user(client, as_user):
    a, b = as_user(), as_user()
    assert (await client.get(PREFS, headers=a)).json() == DEFAULTS
    r = await client.patch(PREFS, json={"weekly_summary": True}, headers=a)
    assert r.json() == DEFAULTS | {"weekly_summary": True}
    r = await client.patch(PREFS, json={"notify_tier": True}, headers=a)
    assert r.json() == DEFAULTS | {"weekly_summary": True, "notify_tier": True}
    assert (await client.get(PREFS, headers=a)).json() == r.json()  # the row is stored
    assert (await client.get(PREFS, headers=b)).json() == DEFAULTS


async def test_preferences_reject_unknown_fields_and_bad_values(client, as_user):
    h = as_user()
    r = await client.patch(PREFS, json={"notify_tier": "maybe"}, headers=h)
    assert r.status_code == 422
    r = await client.patch(PREFS, json={"theme": "dark"}, headers=h)
    assert r.status_code == 422
    assert (await client.get(PREFS, headers=h)).json() == DEFAULTS


async def _insert(user_id, kind, ref, created_at, target="user:x"):
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO tb_notification (kind, channel, target, user_id, ref, payload, "
                "created_at) VALUES (:k, 'email', :t, :u, :r, '{\"secret\": 1}', :c)"
            ),
            {"k": kind, "t": target, "u": user_id, "r": ref, "c": created_at},
        )


async def test_notifications_are_the_callers_own_newest_first_without_secrets(client, as_user):
    me, other = uuid.uuid4(), uuid.uuid4()
    now = datetime.now(UTC)
    await _insert(me, "alert", "old", now - timedelta(hours=2), target="me@example.com")
    await _insert(me, "alert", "new", now - timedelta(hours=1))
    await _insert(other, "alert", "theirs", now)
    r = await client.get("/api/v1/notifications", headers=as_user(me))
    assert r.status_code == 200
    rows = r.json()
    assert [x["kind"] for x in rows] == ["alert", "alert"]
    assert rows[0]["created_at"] > rows[1]["created_at"]
    assert set(rows[0]) == {"id", "kind", "channel", "status", "created_at", "sent_at"}
    assert "me@example.com" not in r.text and "secret" not in r.text
    assert (await client.get("/api/v1/notifications", headers=as_user())).json() == []


async def test_notifications_are_limited_to_fifty(client, as_user):
    me, now = uuid.uuid4(), datetime.now(UTC)
    for i in range(51):
        await _insert(me, "weekly", f"w{i}", now - timedelta(minutes=i))
    r = await client.get("/api/v1/notifications", headers=as_user(me))
    assert len(r.json()) == 50


def _operations():
    paths = app.openapi()["paths"]
    return {(m.upper(), p) for p, ops in paths.items() for m in ops} - {("GET", "/api/v1/health")}


async def test_every_route_answers_401_without_identity(client, as_user):
    assert _operations() == {
        ("GET", PREFS),
        ("PATCH", PREFS),
        ("GET", "/api/v1/notifications"),
        ("POST", "/api/v1/notifications/test"),
    }, "a new route needs its 401 guard checked here"
    for method, path in _operations():
        for headers in (
            {},
            {"X-Account-Id": str(uuid.uuid4())},
            {**as_user(), "X-Gateway-Key": "x"},
        ):
            r = await client.request(
                method, path, headers=headers, json={} if method == "PATCH" else None
            )
            assert r.status_code == 401, (method, path, headers)
            assert r.json()["code"] == "invalid_credentials"


async def test_health_ok(client):
    r = await client.get("/api/v1/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


class _DownSession:
    def __init__(self, exc):
        self.exc = exc

    async def execute(self, *_a, **_k):
        raise self.exc


@pytest.mark.parametrize(
    "exc",
    [OperationalError("SELECT 1", {}, ConnectionRefusedError("refused")), socket.gaierror("dns")],
)
async def test_health_503_when_the_database_is_down(client, exc):
    async def dep():
        yield _DownSession(exc)

    app.dependency_overrides[get_session] = dep
    try:
        r = await client.get("/api/v1/health")
    finally:
        app.dependency_overrides.pop(get_session, None)
    assert r.status_code == 503
    assert r.json() == {"detail": "Database unavailable", "code": "database_unavailable"}
    assert r.headers["retry-after"]
