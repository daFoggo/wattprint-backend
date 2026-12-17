import socket
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from notification_service.database import SessionLocal, get_session
from notification_service.main import app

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


async def _insert(
    user_id,
    kind,
    ref,
    created_at,
    *,
    channel="email",
    target="user:x",
    title="",
    body="",
    nav_target=None,
    read_at=None,
):
    async with SessionLocal() as s, s.begin():
        return await s.scalar(
            text(
                "INSERT INTO tb_notification (kind, channel, target, user_id, ref, payload, "
                "title, body, nav_target, created_at, read_at) VALUES (:k, :ch, :t, :u, :r, "
                "'{\"secret\": 1}', :ti, :b, :nt, :c, :ra) RETURNING id"
            ),
            {
                "k": kind,
                "ch": channel,
                "t": target,
                "u": user_id,
                "r": ref,
                "ti": title,
                "b": body,
                "nt": nav_target,
                "c": created_at,
                "ra": read_at,
            },
        )


async def test_notifications_are_the_callers_own_newest_first_without_secrets(client, as_user):
    me, other = uuid.uuid4(), uuid.uuid4()
    now = datetime.now(UTC)
    await _insert(
        me,
        "alert",
        "old",
        now - timedelta(hours=2),
        target="me@example.com",
        title="Old",
        body="Old body",
        nav_target="alerts",
    )
    await _insert(
        me,
        "alert",
        "new",
        now - timedelta(hours=1),
        title="New",
        body="New body",
        nav_target="bill",
    )
    await _insert(me, "feedback", "fb1", now, channel="telegram", target="telegram")
    await _insert(other, "alert", "theirs", now, title="Theirs", body="Nope", nav_target="alerts")
    r = await client.get("/api/v1/notifications", headers=as_user(me))
    assert r.status_code == 200
    rows = r.json()
    assert [(x["kind"], x["title"], x["body"], x["target"]) for x in rows] == [
        ("alert", "New", "New body", "bill"),
        ("alert", "Old", "Old body", "alerts"),
    ]
    assert rows[0]["created_at"] > rows[1]["created_at"]
    assert set(rows[0]) == {
        "id",
        "kind",
        "channel",
        "status",
        "title",
        "body",
        "target",
        "created_at",
        "sent_at",
        "read_at",
        "conversation_id",
    }
    assert rows[0]["read_at"] is None
    assert "me@example.com" not in r.text and "secret" not in r.text
    assert (await client.get("/api/v1/notifications", headers=as_user())).json() == []


async def test_notifications_deduplicate_email_and_push_for_same_event(client, as_user):
    me, now = uuid.uuid4(), datetime.now(UTC)
    await _insert(
        me,
        "alert",
        "ev1",
        now - timedelta(minutes=2),
        channel="email",
        title="Alert",
        body="Body",
        nav_target="alerts",
    )
    push_id = await _insert(
        me,
        "alert",
        "ev1",
        now - timedelta(minutes=2),
        channel="push",
        title="Alert",
        body="Body",
        nav_target="alerts",
    )
    weekly_id = await _insert(
        me,
        "weekly",
        "w1",
        now - timedelta(minutes=1),
        channel="email",
        title="Weekly",
        body="Summary",
        nav_target="stats",
    )
    r = await client.get("/api/v1/notifications", headers=as_user(me))
    assert r.status_code == 200
    rows = r.json()
    assert [x["id"] for x in rows] == [str(weekly_id), str(push_id)]


async def test_notifications_are_limited_to_fifty(client, as_user):
    me, now = uuid.uuid4(), datetime.now(UTC)
    for i in range(51):
        await _insert(me, "weekly", f"w{i}", now - timedelta(minutes=i))
    r = await client.get("/api/v1/notifications", headers=as_user(me))
    assert len(r.json()) == 50


async def test_device_token_register_transfer_delete_and_validation(client, as_user):
    a, b = uuid.uuid4(), uuid.uuid4()
    ha, hb = as_user(a), as_user(b)
    url = "/api/v1/notifications/devices"

    async def owner(token):
        async with SessionLocal() as s:
            return await s.scalar(
                text("SELECT user_id FROM tb_device_token WHERE token = :t"), {"t": token}
            )

    r = await client.put(url, json={"token": "tok-1", "platform": "android"}, headers=ha)
    assert r.status_code == 204
    assert await owner("tok-1") == a

    # Idempotent repeat by same user
    r = await client.put(url, json={"token": "tok-1", "platform": "android"}, headers=ha)
    assert r.status_code == 204
    assert await owner("tok-1") == a

    # Token owned by another user transfers ownership
    r = await client.put(url, json={"token": "tok-1", "platform": "android"}, headers=hb)
    assert r.status_code == 204
    assert await owner("tok-1") == b

    # Previous owner cannot delete B's token
    r = await client.request("DELETE", url, json={"token": "tok-1"}, headers=ha)
    assert r.status_code == 204
    assert await owner("tok-1") == b

    # Owner deletes token; repeat is 204
    r = await client.request("DELETE", url, json={"token": "tok-1"}, headers=hb)
    assert r.status_code == 204
    assert await owner("tok-1") is None
    r = await client.request("DELETE", url, json={"token": "tok-1"}, headers=hb)
    assert r.status_code == 204

    # Invalid payloads rejected
    for bad in (
        {"token": "", "platform": "android"},
        {"token": "   ", "platform": "android"},
        {"token": "tok-2", "platform": "web"},
        {"token": "tok-2", "platform": "android", "extra": 1},
    ):
        assert (await client.put(url, json=bad, headers=ha)).status_code == 422
    assert (await client.request("DELETE", url, json={"token": ""}, headers=ha)).status_code == 422


async def test_mark_notification_read_and_read_all(client, as_user):
    me, other = uuid.uuid4(), uuid.uuid4()
    now = datetime.now(UTC)
    email_id = await _insert(me, "alert", "ev1", now - timedelta(minutes=3), channel="email")
    push_id = await _insert(me, "alert", "ev1", now - timedelta(minutes=3), channel="push")
    second_id = await _insert(me, "weekly", "w1", now - timedelta(minutes=2), channel="email")
    other_id = await _insert(other, "alert", "ev2", now - timedelta(minutes=1), channel="push")

    # Cannot mark another user's or unknown notification read
    for bad_id in (other_id, uuid.uuid4()):
        r = await client.post(f"/api/v1/notifications/{bad_id}/read", headers=as_user(me))
        assert r.status_code == 404 and r.json()["code"] == "notification_not_found"

    # Marking one channel marks sibling rows of the same event read
    r = await client.post(f"/api/v1/notifications/{push_id}/read", headers=as_user(me))
    assert r.status_code == 204
    async with SessionLocal() as s:
        reads = (
            await s.execute(
                text("SELECT id, read_at FROM tb_notification WHERE id IN (:a, :b, :c)"),
                {"a": email_id, "b": push_id, "c": second_id},
            )
        ).all()
    by_id = {row[0]: row[1] for row in reads}
    assert by_id[email_id] is not None and by_id[push_id] is not None
    assert by_id[second_id] is None

    # Repeat keeps the original read_at
    first_read_at = by_id[push_id]
    r = await client.post(f"/api/v1/notifications/{push_id}/read", headers=as_user(me))
    assert r.status_code == 204
    async with SessionLocal() as s:
        again = await s.scalar(
            text("SELECT read_at FROM tb_notification WHERE id = :id"), {"id": push_id}
        )
    assert again == first_read_at

    # read-all marks remaining caller rows without touching other users
    r = await client.post("/api/v1/notifications/read-all", headers=as_user(me))
    assert r.status_code == 204
    rows = (await client.get("/api/v1/notifications", headers=as_user(me))).json()
    assert all(x["read_at"] is not None for x in rows)
    other_rows = (await client.get("/api/v1/notifications", headers=as_user(other))).json()
    assert other_rows[0]["read_at"] is None


def _operations():
    paths = app.openapi()["paths"]
    return {(m.upper(), p) for p, ops in paths.items() for m in ops} - {("GET", "/api/v1/health")}


async def test_every_route_answers_401_without_identity(client, as_user):
    assert _operations() == {
        ("GET", PREFS),
        ("PATCH", PREFS),
        ("GET", "/api/v1/notifications"),
        ("POST", "/api/v1/notifications/test"),
        ("PUT", "/api/v1/notifications/devices"),
        ("DELETE", "/api/v1/notifications/devices"),
        ("POST", "/api/v1/notifications/{notification_id}/read"),
        ("POST", "/api/v1/notifications/read-all"),
    }, "a new route needs its 401 guard checked here"
    for method, path in _operations():
        concrete = path.replace("{notification_id}", str(uuid.uuid4()))
        for headers in (
            {},
            {"X-Account-Id": str(uuid.uuid4())},
            {**as_user(), "X-Gateway-Key": "x"},
        ):
            r = await client.request(
                method,
                concrete,
                headers=headers,
                json={} if method in ("PATCH", "PUT", "DELETE") else None,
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


INTERNAL = "/api/v1/internal/users/{}"


@pytest.fixture
def service_key(monkeypatch):
    from notification_service.settings import settings

    monkeypatch.setattr(settings, "internal_service_key", "svc-key")
    return {"X-Service-Key": "svc-key"}


@pytest.mark.parametrize(
    "method,path,body",
    [("PATCH", "/preferences", {"notify_tier": True}), ("POST", "/notifications/read-all", None)],
)
async def test_internal_user_routes_need_the_service_key(
    client, service_key, as_user, method, path, body
):
    url = INTERNAL.format(uuid.uuid4()) + path
    # a user's gateway headers are not the service key
    for headers in ({}, {"X-Service-Key": "wrong"}, as_user()):
        r = await client.request(method, url, headers=headers, json=body)
        assert (r.status_code, r.json()["code"]) == (403, "service_key_invalid")


async def test_internal_preferences_return_previous_and_reject_unknown(
    client, service_key, as_user
):
    me, other = uuid.uuid4(), uuid.uuid4()
    url = INTERNAL.format(me) + "/preferences"
    r = await client.patch(url, json={"notify_tier": True}, headers=service_key)
    assert r.status_code == 200
    assert r.json() == {
        "previous": DEFAULTS,
        "preferences": {**DEFAULTS, "notify_tier": True},
    }
    r = await client.patch(url, json={"notify_tier": False}, headers=service_key)
    assert r.json()["previous"]["notify_tier"] is True  # what undo restores
    for bad in ({"theme": "dark"}, {"notify_tier": "maybe"}, {"user_id": str(other)}):
        r = await client.patch(url, json=bad, headers=service_key)
        assert r.status_code == 422, bad
    # the public route stays the caller's own: it cannot name another user
    r = await client.patch(PREFS, json={"user_id": str(other)}, headers=as_user(me))
    assert r.status_code == 422
    assert (await client.get(PREFS, headers=as_user(other))).json() == DEFAULTS


async def test_internal_read_all_counts_only_that_users_unread(client, service_key, as_user):
    me, other = uuid.uuid4(), uuid.uuid4()
    now = datetime.now(UTC)
    await _insert(me, "alert", "ev1", now, channel="push")
    await _insert(me, "weekly", "w1", now, channel="email")
    await _insert(other, "alert", "ev2", now, channel="push")
    url = INTERNAL.format(me) + "/notifications/read-all"
    assert (await client.post(url, headers=service_key)).json() == {"marked": 2}
    assert (await client.post(url, headers=service_key)).json() == {"marked": 0}
    other_rows = (await client.get("/api/v1/notifications", headers=as_user(other))).json()
    assert other_rows[0]["read_at"] is None
