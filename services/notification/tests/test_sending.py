"""Both phases of target.md 7.1 against the real notification test database. Account and energy
are MockTransport behind ServiceClient; send_email and Telegram are fakes."""

import json
import logging
import sys
import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import text
from wattprint_common import events

from notification_service.database import SessionLocal
from notification_service.services import clients, consumers, fcm, sender, weekly
from notification_service.settings import settings

HOME = uuid.uuid4()
NOW = datetime.now(UTC) + timedelta(minutes=1)  # replaced for each test by fresh_now below
MONDAY_9 = datetime(2026, 11, 30, 2, 0, tzinfo=UTC)  # 09:00 in Vietnam
SUMMARY = {
    "kwh_last": 50.0,
    "kwh_before": 40.0,
    "bill_kwh": None,
    "bill_amount_vnd": None,
    "open_alerts": 1,
}


def member(uid, *, role="owner", detail="hourly", consent=True, active=True):
    return {
        "user_id": str(uid),
        "email": f"{uid}@example.com",
        "role": role,
        "detail": detail,
        "email_consent": consent,
        "active": active,
    }


class World:
    def __init__(self):
        self.members: list[dict] = []
        self.alert_status: str | None = "open"
        self.down = False
        self.summary_calls = 0
        self.sent: list[tuple[str, str, str]] = []
        self.mail_error: Exception | None = None
        self.homeless: set[str] = set()  # users the account no longer has in this home

    def user(self, uid):
        m = next((m for m in self.members if m["user_id"] == str(uid)), None)
        home = None if str(uid) in self.homeless else str(HOME)
        return m and {**m, "home_id": home, "home_name": "Nhà A"}

    def handle(self, req: httpx.Request) -> httpx.Response:
        assert req.headers["x-service-key"] == "svc-key"
        path = req.url.path
        if self.down:
            raise httpx.ConnectError("down")
        if path.endswith("/recipients"):
            return httpx.Response(200, json={"members": self.members})
        if path.endswith("/recipient"):
            u = self.user(path.split("/")[-2])
            return httpx.Response(200, json=u) if u else httpx.Response(404)
        if path.endswith("/status"):
            if self.alert_status is None:
                return httpx.Response(404)
            return httpx.Response(200, json={"status": self.alert_status})
        if path.endswith("/weekly-summary"):
            self.summary_calls += 1
            assert req.url.params["week"] == "2026-W49"
            assert req.url.params["user_id"]  # a plan is the member's own
            return httpx.Response(200, json=SUMMARY)
        return httpx.Response(500)


@pytest.fixture(autouse=True)
def fresh_now(monkeypatch):
    """Rows are due at the real now(); the sender's clock must be later than that at test time,
    not at import (a long run before this file made the import-time value stale)."""
    monkeypatch.setattr(sys.modules[__name__], "NOW", datetime.now(UTC) + timedelta(minutes=1))


@pytest.fixture
def world(monkeypatch):
    w = World()
    monkeypatch.setattr(settings, "internal_service_key", "svc-key")

    monkeypatch.setattr(clients, "_made", {})
    monkeypatch.setattr(clients, "_transport", httpx.MockTransport(w.handle))

    async def fake_send(to, subject, body):
        if w.mail_error:
            raise w.mail_error
        w.sent.append((to, subject, body))

    monkeypatch.setattr(sender, "send_email", fake_send)
    return w


async def prefs(uid, **kw):
    cols = {"notify_anomaly": False, "notify_tier": False, "weekly_summary": False, **kw}
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO tb_preference (user_id, notify_anomaly, notify_tier, weekly_summary) "
                "VALUES (:u, :notify_anomaly, :notify_tier, :weekly_summary)"
            ),
            {"u": uid, **cols},
        )


async def rows(where="true"):
    async with SessionLocal() as s:
        r = await s.execute(text(f"SELECT * FROM tb_notification WHERE {where} ORDER BY id"))
        return [dict(x._mapping) for x in r]


def alert(
    *, kind="usage_anomaly", payload=None, owner=None, age=timedelta(0), dedup="d1", eid=None
):
    payload = payload or {
        "start": "x",
        "excess_kwh": 2.0,
        "excess_vnd": 6000,
        "activity_ratio": 1,
    }
    return {
        "event_id": str(eid or uuid.uuid4()),
        "alert_id": str(uuid.uuid4()),
        "home_id": str(HOME),
        "kind": kind,
        "severity": "warning",
        "ts": (NOW - age).isoformat(),
        "device_name": "Ấm",
        "payload": payload,
        "dedup_key": dedup,
        "watch_owner_id": owner and str(owner),
    }


async def receive(body, handler=consumers.on_alert, consumer="notification.alerts"):
    return await events.handle_message(
        SessionLocal, consumer, uuid.UUID(body["event_id"]), body, handler
    )


async def one_member(world, **kw):
    uid = uuid.uuid4()
    world.members.append(member(uid, **{k: v for k, v in kw.items() if k != "pref"}))
    await prefs(uid, **kw.get("pref", {"notify_anomaly": True}))
    return uid


async def test_the_same_event_twice_makes_one_parent_and_one_mail(world):
    await one_member(world)
    first = alert(eid=uuid.uuid4())
    assert await receive(first) == "done"
    assert await receive(first) == "duplicate"
    assert await receive(alert()) == "done"  # another event, same alert today: same ref
    parents = await rows("parent_id IS NULL")
    assert len(parents) == 1 and parents[0]["target"] == f"home:{HOME}"
    assert parents[0]["status"] == "PENDING"
    await sender.run_once(NOW)
    await sender.run_once(NOW + timedelta(seconds=10))
    assert len(world.sent) == 1
    assert (await rows("parent_id IS NULL"))[0]["status"] == "SENT"
    log = await rows("kind = 'alert' AND user_id IS NOT NULL")
    assert [r["status"] for r in log] == ["SENT"]
    async with SessionLocal() as s:
        out = (await s.execute(text("SELECT party, purpose, data FROM tb_outbound_log"))).all()
    assert [tuple(r) for r in out] == [("smtp", "email", ["email address", "alert"])]


async def test_smtp_failure_retries_at_1_5_30_minutes_then_dead(world, caplog):
    await one_member(world)
    await receive(alert())
    world.mail_error = ConnectionError("smtp down")
    t = NOW
    await sender.run_once(t)  # expands, first failure
    child = lambda: rows("user_id IS NOT NULL")  # noqa: E731
    (c,) = await child()
    assert (c["status"], c["attempts"], c["last_error"]) == ("PENDING", 1, "ConnectionError")
    assert c["next_attempt_at"] == t + timedelta(minutes=1)
    await sender.run_once(t + timedelta(seconds=30))
    assert (await child())[0]["attempts"] == 1  # not due yet
    for _ in range(4):  # +5, +30, +30 minutes, then DEAD
        t = (await child())[0]["next_attempt_at"]
        await sender.run_once(t)
    (c,) = await child()
    assert (c["status"], c["attempts"]) == ("DEAD", 5)
    assert str(c["id"]) in caplog.text
    await sender.run_once(t + timedelta(days=1))
    world.mail_error = None
    await sender.run_once(t + timedelta(days=2))
    assert world.sent == []


async def test_consent_withdrawn_between_event_and_send_sends_nothing(world):
    uid = await one_member(world)
    await receive(alert())
    await sender.expand_parents(NOW)
    assert len(await rows("user_id IS NOT NULL")) == 1
    world.members[0]["email_consent"] = False
    await sender.deliver(NOW)
    assert world.sent == []
    assert (await rows("user_id = :u".replace(":u", f"'{uid}'")))[0]["status"] == "SKIPPED"


async def test_a_member_cut_to_daily_after_queueing_gets_the_generic_text(world):
    await one_member(world, detail="full")
    await receive(alert())
    await sender.expand_parents(NOW)
    world.members[0]["detail"] = "daily"
    await sender.deliver(NOW)
    ((_, subject, body),) = world.sent
    assert subject == "WattPrint: Nhà bạn có cảnh báo mới" and "Ấm" not in body
    (listed,) = await rows("user_id IS NOT NULL AND channel = 'email'")
    assert listed["title"] == "Nhà bạn có cảnh báo mới" and "Ấm" not in listed["body"]


async def test_daily_member_gets_the_generic_text_without_device(world):
    await one_member(world, detail="daily")
    await one_member(world, detail="hourly")
    await receive(alert())
    await sender.run_once(NOW)
    by = {to.split("@")[0]: (s, b) for to, s, b in world.sent}
    texts = sorted(world.sent, key=lambda m: "Ấm" in m[2])
    generic, full = texts
    assert generic[1] == "WattPrint: Nhà bạn có cảnh báo mới" and "Ấm" not in generic[2]
    assert "Ấm" in full[2] and "/dashboard/alerts" in full[2] and by


async def test_a_watch_alert_reaches_only_its_owner(world):
    a = await one_member(world)
    await one_member(world)
    w = {"watch_id": "w1", "label": "Điện", "op": "gt", "threshold": 5, "unit": "kwh", "value": 6}
    await receive(alert(kind="watch_hit", payload=w, owner=a))
    await sender.run_once(NOW)
    assert [to for to, *_ in world.sent] == [f"{a}@example.com"]


async def test_viewer_inactive_no_consent_and_no_preference_are_excluded(world):
    await one_member(world, role="viewer")
    await one_member(world, active=False)
    await one_member(world, consent=False)
    await one_member(world, pref={})  # row with everything off
    nopref = uuid.uuid4()
    world.members.append(member(nopref))  # never saved a choice: off
    await receive(alert())
    await sender.run_once(NOW)
    assert world.sent == []
    assert (await rows("parent_id IS NULL"))[0]["status"] == "SKIPPED"


async def test_tier_near_needs_notify_tier(world):
    await one_member(world, pref={"notify_anomaly": True})
    t = await one_member(world, pref={"notify_tier": True})
    tier = {"days": 2, "tier_no": 4, "from_kwh": 200, "price_per_kwh": 2900}
    await receive(alert(kind="tier_near", payload=tier))
    await sender.run_once(NOW)
    assert [to for to, *_ in world.sent] == [f"{t}@example.com"]


async def test_account_down_reschedules_without_counting_then_succeeds(world):
    await one_member(world)
    await receive(alert())
    world.down = True
    await sender.run_once(NOW)
    (p,) = await rows("parent_id IS NULL")
    assert (p["status"], p["attempts"]) == ("PENDING", 0)
    assert p["next_attempt_at"] == NOW + timedelta(seconds=30)
    world.down = False
    await sender.run_once(NOW + timedelta(seconds=10))
    assert world.sent == []  # not due yet
    await sender.run_once(NOW + timedelta(seconds=31))
    assert len(world.sent) == 1


async def test_account_down_at_send_time_does_not_count_either(world):
    await one_member(world)
    await receive(alert())
    await sender.expand_parents(NOW)
    world.down = True
    await sender.deliver(NOW)
    (c,) = await rows("user_id IS NOT NULL")
    assert (c["status"], c["attempts"], c["lease_token"]) == ("PENDING", 0, None)
    world.down = False
    await sender.deliver(NOW + timedelta(seconds=31))
    assert len(world.sent) == 1


@pytest.mark.parametrize("status", ["resolved", None])
async def test_a_closed_or_gone_alert_is_skipped(world, status):
    await one_member(world)
    world.alert_status = status
    await receive(alert())
    await sender.run_once(NOW)
    assert world.sent == [] and (await rows())[0]["status"] == "SKIPPED"


async def test_a_stale_alert_is_skipped(world):
    await one_member(world)
    await receive(alert(age=timedelta(days=1, hours=1)))
    await sender.run_once(NOW)
    assert world.sent == [] and (await rows())[0]["status"] == "SKIPPED"


async def test_an_expired_lease_is_claimed_again_and_counts(world):
    uid = await one_member(world)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO tb_notification (kind, channel, target, user_id, ref, payload, "
                "status, lease_token, lease_until, attempts) VALUES ('test', 'email', :t, :u, "
                '\'r\', \'{"subject": "s", "body": "b"}\', \'SENDING\', gen_random_uuid(), '
                ":until, 1)"
            ),
            {"t": f"user:{uid}", "u": uid, "until": NOW - timedelta(seconds=1)},
        )
    await sender.run_once(NOW)
    assert len(world.sent) == 1
    (c,) = await rows()
    assert (c["status"], c["attempts"]) == ("SENT", 2)


async def test_a_live_lease_is_left_alone(world):
    uid = await one_member(world)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO tb_notification (kind, channel, target, user_id, ref, status, "
                "lease_token, lease_until) VALUES ('test', 'email', :t, :u, 'r', 'SENDING', "
                "gen_random_uuid(), :until)"
            ),
            {"t": f"user:{uid}", "u": uid, "until": NOW + timedelta(seconds=30)},
        )
    await sender.run_once(NOW)
    assert world.sent == []


async def test_weekly_is_queued_once_per_week_on_monday_from_eight(world):
    uid = await one_member(world, pref={"weekly_summary": True})
    viewer = await one_member(world, role="viewer", pref={"weekly_summary": True})
    await one_member(world, pref={})  # did not ask
    await weekly.run_once(MONDAY_9 - timedelta(hours=2))  # 07:00
    await weekly.run_once(MONDAY_9 + timedelta(days=1))  # Tuesday
    assert await rows() == []
    await weekly.run_once(MONDAY_9)
    await weekly.run_once(MONDAY_9 + timedelta(minutes=5))
    (r,) = await rows()
    assert (r["kind"], r["ref"], r["user_id"]) == ("weekly", f"2026-W49:{HOME}", uid)
    assert world.summary_calls == 1 and viewer != uid
    await sender.run_once(MONDAY_9)
    to, subject, body = world.sent[0]
    assert to == f"{uid}@example.com" and subject == "WattPrint: tóm tắt tuần của Nhà A"
    assert "50,0 kWh, nhiều hơn tuần trước 25%." in body
    async with SessionLocal() as s:
        data = await s.scalar(text("SELECT data FROM tb_outbound_log"))
    assert data == ["email address", "weekly summary"]


async def test_one_failing_weekly_user_does_not_stop_the_others(world):
    a = await one_member(world, pref={"weekly_summary": True})
    b = await one_member(world, pref={"weekly_summary": True})
    original = world.user

    def flaky(uid):
        if str(uid) == str(a):
            raise httpx.ConnectError("boom")
        return original(uid)

    world.user = flaky
    await weekly.run_once(MONDAY_9)
    assert [r["user_id"] for r in await rows()] == [b]


async def test_a_member_removed_after_the_expansion_gets_nothing_more(world):
    """D9-1: a removed or departed member gets nothing more (checked at send time)."""
    stay = await one_member(world)
    gone = await one_member(world)
    left = await one_member(world)
    await receive(alert())
    world.mail_error = ConnectionError("smtp down")
    await sender.run_once(NOW)  # expanded for all three, every send fails
    assert len(await rows("user_id IS NOT NULL")) == 3 and world.sent == []
    world.mail_error = None
    world.homeless |= {str(gone)}  # removed
    world.members = [m for m in world.members if m["user_id"] != str(left)]  # departed: unknown
    await sender.run_once(NOW + timedelta(minutes=2))
    assert [to for to, *_ in world.sent] == [f"{stay}@example.com"]
    by = {r["user_id"]: r["status"] for r in await rows("user_id IS NOT NULL")}
    assert by == {stay: "SENT", gone: "SKIPPED", left: "SKIPPED"}


async def test_a_weekly_member_without_a_home_is_skipped_before_energy(world):
    uid = await one_member(world, pref={"weekly_summary": True})
    world.homeless.add(str(uid))
    await weekly.run_once(MONDAY_9)
    assert world.summary_calls == 0 and await rows() == []


# --- Telegram ----------------------------------------------------------------------------------


def lagging():
    return {"event_id": str(uuid.uuid4()), "home_ids": ["h1", "h2"], "lag_days": 3}


async def test_a_shared_thumbs_down_is_logged_for_the_user_who_gave_it(world, monkeypatch):
    monkeypatch.setattr(settings, "feedback_telegram_token", "T")
    monkeypatch.setattr(settings, "feedback_telegram_chat", "42")
    monkeypatch.setattr(
        sender, "_transport", httpx.MockTransport(lambda r: httpx.Response(200, json={}))
    )
    me = uuid.uuid4()
    fb = {"event_id": str(uuid.uuid4()), "message_id": "m1", "share_content": True,
          "question": "Q?", "answer": "A!", "user_id": str(me), "home_id": str(HOME),
          "data": ["rating", "question", "answer"]}  # fmt: skip
    await receive(fb, consumers.on_ops, "notification.ops")
    await receive(lagging(), consumers.on_ops, "notification.ops")
    await sender.run_once(NOW)
    async with SessionLocal() as s:
        out = (
            await s.execute(text("SELECT user_id, party, purpose, data FROM tb_outbound_log"))
        ).all()
    assert sorted(map(tuple, out), key=lambda r: r[2]) == [
        (me, "telegram", "feedback", ["rating", "question", "answer"]),
        (None, "telegram", "nilm_lag", ["home_id"]),
    ]


async def test_telegram_unset_marks_the_row_skipped(world, monkeypatch):
    monkeypatch.setattr(settings, "feedback_telegram_token", "")
    await receive(lagging(), consumers.on_ops, "notification.ops")
    await sender.run_once(NOW)
    (r,) = await rows()
    assert (r["channel"], r["kind"], r["status"]) == ("telegram", "nilm_lag", "SKIPPED")


async def test_telegram_set_posts_once_and_never_logs_the_token(world, monkeypatch, caplog):
    monkeypatch.setattr(settings, "feedback_telegram_token", "SECRET-TOKEN")
    monkeypatch.setattr(settings, "feedback_telegram_chat", "42")
    posts = []

    def ok(req):
        posts.append(req)
        return httpx.Response(200, json={"ok": True})

    monkeypatch.setattr(sender, "_transport", httpx.MockTransport(ok))
    fb = {"event_id": str(uuid.uuid4()), "message_id": "m1", "share_content": True,
          "question": "Q?", "answer": "A!"}  # fmt: skip
    private = {"event_id": str(uuid.uuid4()), "message_id": "m2", "share_content": False}
    await receive(fb, consumers.on_ops, "notification.ops")
    await receive(private, consumers.on_ops, "notification.ops")
    await sender.run_once(NOW)
    await sender.run_once(NOW + timedelta(seconds=10))
    assert len(posts) == 2 and posts[0].url.path == "/botSECRET-TOKEN/sendMessage"
    assert b"Q?" in posts[0].content and b"Q?" not in posts[1].content
    assert {r["status"] for r in await rows()} == {"SENT"}

    def boom(req):
        raise httpx.ConnectError(f"cannot reach {req.url}")

    monkeypatch.setattr(sender, "_transport", httpx.MockTransport(boom))
    with caplog.at_level(logging.DEBUG):
        await receive(lagging(), consumers.on_ops, "notification.ops")
        await sender.run_once(NOW)
    (r,) = await rows("kind = 'nilm_lag'")
    assert (r["status"], r["last_error"]) == ("PENDING", "ConnectError")
    assert "SECRET-TOKEN" not in caplog.text


async def test_telegram_text_is_cut_to_what_telegram_accepts(world, monkeypatch):
    monkeypatch.setattr(settings, "feedback_telegram_token", "T")
    monkeypatch.setattr(settings, "feedback_telegram_chat", "42")
    posts = []

    def ok(req):
        posts.append(json.loads(req.content))
        return httpx.Response(200, json={"ok": True})

    monkeypatch.setattr(sender, "_transport", httpx.MockTransport(ok))
    long = {"event_id": str(uuid.uuid4()), "message_id": "m", "share_content": True,
            "question": "q" * 5000, "answer": "a"}  # fmt: skip
    await receive(long, consumers.on_ops, "notification.ops")
    await sender.run_once(NOW)
    assert len(posts) == 1 and len(posts[0]["text"]) <= 3500


async def test_a_malformed_token_retries_without_raising_or_leaking(world, monkeypatch, caplog):
    monkeypatch.setattr(settings, "feedback_telegram_token", "bad token\n")
    monkeypatch.setattr(settings, "feedback_telegram_chat", "-100")
    with caplog.at_level(logging.DEBUG):
        await receive(lagging(), consumers.on_ops, "notification.ops")
        await sender.run_once(NOW)  # httpx.InvalidURL is not an HTTPError: must not escape
    (r,) = await rows()
    assert r["status"] == "PENDING" and "bad token" not in caplog.text


# --- routes ------------------------------------------------------------------------------------


async def test_test_endpoint_is_idempotent_and_needs_the_key(world, client, as_user):
    uid = await one_member(world)
    h = as_user(uid)
    assert (await client.post("/api/v1/notifications/test", headers=h)).status_code == 422
    r1 = await client.post("/api/v1/notifications/test", headers={**h, "Idempotency-Key": "k1"})
    world.down = True  # a repeat answers from the store, with no call
    r2 = await client.post("/api/v1/notifications/test", headers={**h, "Idempotency-Key": "k1"})
    assert r1.status_code == r2.status_code == 202 and r1.json() == r2.json()
    assert r1.json()["status"] == "PENDING"
    world.down = False
    assert len(await rows("kind = 'test'")) == 1
    await sender.run_once(NOW)
    assert world.sent[0][0] == f"{uid}@example.com"


async def test_test_endpoint_refuses_without_email_consent(world, client, as_user):
    uid = await one_member(world, consent=False)
    r = await client.post(
        "/api/v1/notifications/test", headers={**as_user(uid), "Idempotency-Key": "k"}
    )
    assert r.status_code == 409 and r.json()["code"] == "no_email_consent"
    assert await rows() == []


async def test_internal_outbound_needs_the_service_key(world, client):
    uid = await one_member(world)
    await receive(alert())
    await sender.run_once(NOW)
    url = f"/api/v1/internal/outbound?user_id={uid}"
    for headers in ({}, {"X-Service-Key": "wrong"}):
        r = await client.get(url, headers=headers)
        assert r.status_code == 403 and r.json()["code"] == "service_key_invalid"
    r = await client.get(url, headers={"X-Service-Key": "svc-key"})
    (row,) = r.json()
    assert (row["party"], row["purpose"], row["data"]) == (
        "smtp",
        "email",
        ["email address", "alert"],
    )
    assert set(row) == {"created_at", "party", "purpose", "data", "detail"}
    other = await client.get(
        f"/api/v1/internal/outbound?user_id={uuid.uuid4()}", headers={"X-Service-Key": "svc-key"}
    )
    assert other.json() == []


async def _seed_user_rows(uid):
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO tb_device_token (token, user_id, platform) "
                "VALUES (:tok, :u, 'android')"
            ),
            {"tok": f"tok-{uid}", "u": uid},
        )
        await s.execute(
            text(
                "INSERT INTO tb_notification (kind, channel, target, user_id, ref) "
                "VALUES ('weekly', 'email', :t, :u, 'r'), ('weekly', 'push', :t, :u, 'r')"
            ),
            {"t": f"user:{uid}", "u": uid},
        )
        await s.execute(
            text("INSERT INTO tb_outbound_log (user_id, party, purpose, data) "
                 "VALUES (:u, 'smtp', 'email', '{}')"),
            {"u": uid},
        )  # fmt: skip


async def _counts(uid):
    async with SessionLocal() as s:
        return [
            await s.scalar(text(f"SELECT count(*) FROM {t} WHERE user_id = :u"), {"u": uid})
            for t in ("tb_device_token", "tb_preference", "tb_notification", "tb_outbound_log")
        ]


async def test_erase_removes_one_users_rows_and_twice_is_fine(world, client):
    gone, kept = await one_member(world), await one_member(world)
    for u in (gone, kept):
        await _seed_user_rows(u)
    url = f"/api/v1/internal/users/{gone}/erase"
    for headers in ({}, {"X-Service-Key": "wrong"}):
        r = await client.post(url, headers=headers)
        assert r.status_code == 403 and r.json()["code"] == "service_key_invalid"
    assert await _counts(gone) == [1, 1, 2, 1]  # a refused call erased nothing
    for key in ("k1", "k1", None):  # a repeat, and a call with nothing left to delete
        h = {"X-Service-Key": "svc-key", **({"Idempotency-Key": key} if key else {})}
        assert (await client.post(url, headers=h)).status_code == 200
    assert await _counts(gone) == [0, 0, 0, 0]
    assert await _counts(kept) == [1, 1, 2, 1]


async def test_prune_drops_outbound_rows_older_than_90_days(world):
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO tb_outbound_log (party, purpose, data, created_at) VALUES "
                "('smtp', 'email', '{}', now() - interval '91 days'), "
                "('smtp', 'email', '{}', now())"
            )
        )
    await sender.prune()
    async with SessionLocal() as s:
        assert await s.scalar(text("SELECT count(*) FROM tb_outbound_log")) == 1


async def test_a_guest_expiry_erases_their_rows_once(world):
    uid, other = uuid.uuid4(), uuid.uuid4()
    for u in (uid, other):
        await prefs(u)
        async with SessionLocal() as s, s.begin():
            await s.execute(
                text(
                    "INSERT INTO tb_outbound_log (user_id, party, purpose, data) "
                    "VALUES (:u, 'smtp', 'email', ARRAY['x'])"
                ),
                {"u": u},
            )
    async with SessionLocal() as s, s.begin():
        for u in (uid, other):  # a test mail's repeat guard is keyed by its sender
            await s.execute(
                text("INSERT INTO tb_idempotency (key, response) VALUES (:k, '{}')"),
                {"k": f"{u}:k1"},
            )
    body = {"event_id": str(uuid.uuid4()), "user_id": str(uid)}
    left = text(
        "SELECT (SELECT count(*) FROM tb_preference WHERE user_id = :u) + "
        "(SELECT count(*) FROM tb_outbound_log WHERE user_id = :u)"
    )

    async def count(u):
        async with SessionLocal() as s:
            return await s.scalar(left, {"u": u})

    assert await receive(body, consumers.on_guest, "notification.guest") == "done"
    assert await receive(body, consumers.on_guest, "notification.guest") == "duplicate"
    assert (await count(uid), await count(other)) == (0, 2)
    async with SessionLocal() as s:
        keys = (await s.scalars(text("SELECT key FROM tb_idempotency"))).all()
    assert keys == [f"{other}:k1"]
    async with SessionLocal() as s, s.begin():
        await s.execute(text("DELETE FROM tb_preference WHERE user_id = :u"), {"u": other})
        await s.execute(text("DELETE FROM tb_outbound_log WHERE user_id = :u"), {"u": other})


# --- Push / FCM --------------------------------------------------------------------------------


async def _add_device(uid, token="tok-1"):
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO tb_device_token (token, user_id, platform) VALUES (:t, :u, 'android')"
            ),
            {"t": token, "u": uid},
        )


async def _devices(uid):
    async with SessionLocal() as s:
        return list(
            await s.scalars(
                text("SELECT token FROM tb_device_token WHERE user_id = :u ORDER BY token"),
                {"u": uid},
            )
        )


def _write_adc(tmp_path, name="adc.json", payload=None):
    p = tmp_path / name
    p.write_text(
        json.dumps(
            payload
            or {
                "type": "authorized_user",
                "client_id": "cid",
                "client_secret": "SECRET-CLIENT",
                "refresh_token": "SECRET-REFRESH",
                "quota_project_id": "wattprint-8de4f",
            }
        ),
        encoding="utf-8",
    )
    return p


async def test_alert_creates_push_for_device_and_inbox_row_without_consent_or_device(
    world, client, as_user, monkeypatch, tmp_path
):
    both = await one_member(world, consent=True)
    push_only = await one_member(world, consent=False)
    inbox_only = await one_member(world, consent=False)
    await _add_device(both, "tok-both")
    await _add_device(push_only, "tok-push")

    adc = _write_adc(tmp_path)
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", "")
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(adc))
    monkeypatch.setattr(fcm, "_token_cache", {})

    fcm_reqs = []
    oauth_calls = 0

    def handle_fcm(req: httpx.Request) -> httpx.Response:
        nonlocal oauth_calls
        if req.url.host == "oauth2.googleapis.com":
            oauth_calls += 1
            return httpx.Response(200, json={"access_token": "SECRET-ACCESS", "expires_in": 3600})
        fcm_reqs.append(req)
        return httpx.Response(200, json={"name": "projects/wattprint-8de4f/messages/1"})

    monkeypatch.setattr(fcm, "_transport", httpx.MockTransport(handle_fcm))

    await receive(alert())
    await sender.run_once(NOW)

    # Email went only to the user with email consent; push went to both device owners
    assert [to for to, *_ in world.sent] == [f"{both}@example.com"]
    assert oauth_calls == 1  # cached across sends
    assert len(fcm_reqs) == 2
    sent_by_tok = {}
    for req in fcm_reqs:
        assert req.url.path == "/v1/projects/wattprint-8de4f/messages:send"
        assert req.headers["authorization"] == "Bearer SECRET-ACCESS"
        assert req.headers["x-goog-user-project"] == "wattprint-8de4f"
        msg = json.loads(req.content)["message"]
        sent_by_tok[msg["token"]] = msg
    assert set(sent_by_tok) == {"tok-both", "tok-push"}
    for msg in sent_by_tok.values():
        assert msg["notification"]["title"] == "Điện dùng cao bất thường hôm nay"
        assert msg["data"]["target"] == "alerts"
        assert uuid.UUID(msg["data"]["notification_id"])

    # Every eligible user sees exactly one row in GET /notifications (including inbox_only)
    for uid in (both, push_only, inbox_only):
        got = (await client.get("/api/v1/notifications", headers=as_user(uid))).json()
        assert len(got) == 1
        assert got[0]["title"] == "Điện dùng cao bất thường hôm nay"
        assert got[0]["target"] == "alerts"

    # Outbound log records smtp (both) and fcm (both + push_only), nothing for inbox_only
    async with SessionLocal() as s:
        out = (
            await s.execute(text("SELECT user_id, party, purpose, data FROM tb_outbound_log"))
        ).all()
    assert {(r[0], r[1], r[2], tuple(r[3])) for r in out} == {
        (both, "smtp", "email", ("email address", "alert")),
        (both, "fcm", "push", ("device token", "alert")),
        (push_only, "fcm", "push", ("device token", "alert")),
    }


async def test_fcm_unset_or_empty_file_marks_push_skipped_without_outbound_log(
    world, monkeypatch, tmp_path
):
    uid = await one_member(world, consent=False)
    await _add_device(uid, "tok-1")
    empty = tmp_path / "empty.json"
    empty.write_text("", encoding="utf-8")
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(empty))
    assert not fcm.is_enabled()

    await receive(alert())
    await sender.run_once(NOW)
    (c,) = await rows("user_id IS NOT NULL")
    assert (c["channel"], c["status"]) == ("push", "SKIPPED")
    async with SessionLocal() as s:
        assert await s.scalar(text("SELECT count(*) FROM tb_outbound_log")) == 0


async def test_fcm_service_account_and_impersonated_credentials(monkeypatch, tmp_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    sa = tmp_path / "sa.json"
    sa.write_text(
        json.dumps(
            {
                "type": "service_account",
                "client_email": "fcm@wattprint-8de4f.iam.gserviceaccount.com",
                "private_key": pem,
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(sa))
    monkeypatch.setattr(fcm, "_token_cache", {})

    seen = []

    def handle(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        if req.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "SA-TOKEN", "expires_in": 3600})
        if req.url.host == "iamcredentials.googleapis.com":
            return httpx.Response(
                200,
                json={"accessToken": "IMP-TOKEN", "expireTime": "2099-01-01T00:00:00Z"},
            )
        return httpx.Response(200, json={"name": "ok"})

    monkeypatch.setattr(fcm, "_transport", httpx.MockTransport(handle))
    assert await fcm.send_push("t1", "T", "B", {"notification_id": "1", "target": "bill"}) == "ok"
    assert seen[-1].headers["authorization"] == "Bearer SA-TOKEN"
    assert "x-goog-user-project" not in seen[-1].headers

    imp = tmp_path / "imp.json"
    imp.write_text(
        json.dumps(
            {
                "type": "impersonated_service_account",
                "service_account_impersonation_url": (
                    "https://iamcredentials.googleapis.com/v1/projects/-/"
                    "serviceAccounts/fcm@wattprint-8de4f.iam.gserviceaccount.com:"
                    "generateAccessToken"
                ),
                "source_credentials": {
                    "type": "authorized_user",
                    "client_id": "c",
                    "client_secret": "s",
                    "refresh_token": "r",
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(settings, "fcm_credentials_file", str(imp))
    assert await fcm.send_push("t2", "T", "B", {"notification_id": "2", "target": ""}) == "ok"
    assert seen[-1].headers["authorization"] == "Bearer IMP-TOKEN"


async def test_fcm_unregistered_token_is_deleted_and_valid_sibling_still_delivers(
    world, monkeypatch, tmp_path
):
    a = await one_member(world, consent=False)
    b = await one_member(world, consent=False)
    await _add_device(a, "tok-bad")
    await _add_device(a, "tok-good")
    await _add_device(b, "tok-only-bad")

    adc = _write_adc(tmp_path)
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(adc))
    monkeypatch.setattr(fcm, "_token_cache", {})

    def handle(req: httpx.Request) -> httpx.Response:
        if req.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "AT", "expires_in": 3600})
        tok = json.loads(req.content)["message"]["token"]
        if tok == "tok-bad":
            return httpx.Response(
                404,
                json={
                    "error": {
                        "status": "NOT_FOUND",
                        "details": [{"errorCode": "UNREGISTERED"}],
                    }
                },
            )
        if tok == "tok-only-bad":
            return httpx.Response(
                400,
                json={
                    "error": {
                        "status": "INVALID_ARGUMENT",
                        "message": "The registration token is not a valid FCM registration token",
                    }
                },
            )
        return httpx.Response(200, json={"name": "ok"})

    monkeypatch.setattr(fcm, "_transport", httpx.MockTransport(handle))
    await receive(alert())
    await sender.run_once(NOW)

    assert await _devices(a) == ["tok-good"]
    assert await _devices(b) == []
    by_user = {r["user_id"]: r["status"] for r in await rows("user_id IS NOT NULL")}
    assert by_user == {a: "SENT", b: "SKIPPED"}


async def test_fcm_transient_failure_retries_and_never_leaks_tokens(
    world, monkeypatch, tmp_path, caplog
):
    uid = await one_member(world, consent=False)
    await _add_device(uid, "tok-secret-device")
    adc = _write_adc(tmp_path)
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(adc))
    monkeypatch.setattr(fcm, "_token_cache", {})

    def boom(req: httpx.Request) -> httpx.Response:
        if req.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "SECRET-AT", "expires_in": 3600})
        return httpx.Response(503, json={"error": {"status": "UNAVAILABLE"}})

    monkeypatch.setattr(fcm, "_transport", httpx.MockTransport(boom))
    with caplog.at_level(logging.DEBUG):
        await receive(alert())
        await sender.run_once(NOW)
    (c,) = await rows("user_id IS NOT NULL")
    assert (c["status"], c["attempts"], c["last_error"]) == ("PENDING", 1, "FcmRefusedError")
    assert await _devices(uid) == ["tok-secret-device"]  # transient error keeps the token
    for secret in ("SECRET-AT", "SECRET-CLIENT", "SECRET-REFRESH", "tok-secret-device"):
        assert secret not in caplog.text


async def test_push_respects_daily_downgrade_and_home_removal_at_send_time(
    world, monkeypatch, tmp_path
):
    downgraded = await one_member(world, consent=False, detail="full")
    removed = await one_member(world, consent=False, detail="full")
    await _add_device(downgraded, "tok-down")
    await _add_device(removed, "tok-rem")
    adc = _write_adc(tmp_path)
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(adc))
    monkeypatch.setattr(fcm, "_token_cache", {})

    pushed = []

    async def fake_push(tok, title, body, data):
        pushed.append((tok, title, body, data))
        return "ok"

    monkeypatch.setattr(sender, "send_push", fake_push)
    await receive(alert())
    await sender.expand_parents(NOW)
    world.members[0]["detail"] = "daily"
    world.homeless.add(str(removed))
    await sender.deliver(NOW)

    assert len(pushed) == 1
    tok, title, body, data = pushed[0]
    assert tok == "tok-down" and title == "Nhà bạn có cảnh báo mới" and "Ấm" not in body
    assert data["target"] == "alerts"
    by_user = {r["user_id"]: r["status"] for r in await rows("user_id IS NOT NULL")}
    assert by_user == {downgraded: "SENT", removed: "SKIPPED"}


async def test_weekly_queues_push_without_email_consent_and_inbox_row_without_device(
    world, client, as_user, monkeypatch, tmp_path
):
    push_user = await one_member(world, consent=False, pref={"weekly_summary": True})
    inbox_user = await one_member(world, consent=False, pref={"weekly_summary": True})
    await _add_device(push_user, "tok-w")
    adc = _write_adc(tmp_path)
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(adc))

    pushed = []

    async def fake_push(tok, title, body, data):
        pushed.append((tok, title, body, data))
        return "ok"

    monkeypatch.setattr(sender, "send_push", fake_push)
    await weekly.run_once(MONDAY_9)
    await sender.run_once(MONDAY_9)

    assert world.sent == []
    assert len(pushed) == 1 and pushed[0][0] == "tok-w" and pushed[0][3]["target"] == "stats"
    for uid in (push_user, inbox_user):
        got = (await client.get("/api/v1/notifications", headers=as_user(uid))).json()
        assert len(got) == 1 and got[0]["kind"] == "weekly" and got[0]["target"] == "stats"
    async with SessionLocal() as s:
        out = (
            await s.execute(text("SELECT user_id, party, purpose, data FROM tb_outbound_log"))
        ).all()
    assert [tuple(r) for r in out] == [
        (push_user, "fcm", "push", ["device token", "weekly summary"])
    ]


async def test_tier_near_alert_sets_bill_target_on_push_and_list(
    world, client, as_user, monkeypatch, tmp_path
):
    uid = await one_member(world, consent=False, pref={"notify_tier": True})
    await _add_device(uid, "tok-tier")
    adc = _write_adc(tmp_path)
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(adc))

    pushed = []

    async def fake_push(tok, title, body, data):
        pushed.append(data)
        return "ok"

    monkeypatch.setattr(sender, "send_push", fake_push)
    tier = {"days": 2, "tier_no": 4, "from_kwh": 200, "price_per_kwh": 2900}
    await receive(alert(kind="tier_near", payload=tier))
    await sender.run_once(NOW)

    assert len(pushed) == 1 and pushed[0]["target"] == "bill"
    got = (await client.get("/api/v1/notifications", headers=as_user(uid))).json()
    assert len(got) == 1 and got[0]["target"] == "bill"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(403, json={"error": {"details": [{"errorCode": "SENDER_ID_MISMATCH"}]}}),
        httpx.Response(404, json={"error": {"status": "NOT_FOUND"}}),
        httpx.Response(404, text="not found"),
        httpx.Response(401, json={"error": {"status": "UNAUTHENTICATED"}}),
        httpx.Response(500, json={"error": {"status": "INTERNAL"}}),
    ],
    ids=["wrong-project", "bare-404", "wrong-url", "revoked", "server-error"],
)
async def test_fcm_errors_that_are_not_about_the_token_keep_it(
    world, monkeypatch, tmp_path, response
):
    uid = await one_member(world, consent=False)
    await _add_device(uid, "tok-kept")
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(_write_adc(tmp_path)))
    monkeypatch.setattr(fcm, "_token_cache", {})

    def handle(req: httpx.Request) -> httpx.Response:
        if req.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "AT", "expires_in": 3600})
        return response

    monkeypatch.setattr(fcm, "_transport", httpx.MockTransport(handle))
    await receive(alert())
    await sender.run_once(NOW)
    assert await _devices(uid) == ["tok-kept"]
    assert bool(fcm._token_cache) == (response.status_code != 401)


async def test_a_downgrade_hides_the_listed_text_even_when_push_is_off(world, monkeypatch):
    uid = await one_member(world, consent=False, detail="full")
    await _add_device(uid, "tok-off")
    monkeypatch.setattr(settings, "fcm_project_id", "")
    await receive(alert())
    await sender.expand_parents(NOW)
    world.members[0]["detail"] = "daily"
    await sender.deliver(NOW)
    (row,) = await rows("user_id IS NOT NULL")
    assert row["status"] == "SKIPPED"
    assert row["title"] == "Nhà bạn có cảnh báo mới" and "Ấm" not in row["body"]


def checkin(uid, plan_id, *, home=HOME, verdict="saving"):
    progress = {
        "days_measured": 7,
        "saved_kwh": 4.2,
        "target_kwh": 10,
        "verdict": verdict,
        "days_left": 7,
    }
    return {
        "event_id": str(uuid.uuid4()),
        "user_id": str(uid),
        "home_id": str(home),
        "plan_id": str(plan_id),
        "progress": progress,
    }


async def test_plan_checkin_pushes_once_per_plan_and_opens_the_plan(
    world, client, as_user, monkeypatch, tmp_path
):
    from notification_service.services.templates import plan_line

    uid = await one_member(world, consent=False)
    gone = await one_member(world, consent=False)
    await _add_device(uid, "tok-plan")
    await _add_device(gone, "tok-gone")
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(_write_adc(tmp_path)))
    pushed = []

    async def fake_push(tok, title, body, data):
        pushed.append((tok, title, body, data))
        return "ok"

    monkeypatch.setattr(sender, "send_push", fake_push)
    plan = uuid.uuid4()
    for body in (checkin(uid, plan), checkin(uid, plan), checkin(gone, uuid.uuid4())):
        assert await receive(body, consumers.on_plan_checkin, "notification.plans") == "done"
    world.homeless.add(str(gone))  # left the plan's home before the push went out
    await sender.run_once(NOW)

    assert len(pushed) == 1
    tok, _title, body, data = pushed[0]
    assert tok == "tok-plan" and data["target"] == "plan"
    assert body == plan_line(checkin(uid, plan)["progress"])
    got = (await client.get("/api/v1/notifications", headers=as_user(uid))).json()
    assert [(g["kind"], g["target"], g["body"]) for g in got] == [("plan_checkin", "plan", body)]
    by_user = {r["user_id"]: r["status"] for r in await rows("kind = 'plan_checkin'")}
    assert by_user == {uid: "SENT", gone: "SKIPPED"}


async def test_plan_checkin_for_a_daily_member_hides_the_numbers(world, monkeypatch, tmp_path):
    uid = await one_member(world, consent=False, detail="daily")
    await _add_device(uid, "tok-d")
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(_write_adc(tmp_path)))
    pushed = []

    async def fake_push(tok, title, body, data):
        pushed.append(body)
        return "ok"

    monkeypatch.setattr(sender, "send_push", fake_push)
    await receive(checkin(uid, uuid.uuid4()), consumers.on_plan_checkin, "notification.plans")
    await sender.run_once(NOW)

    assert len(pushed) == 1 and "kWh" not in pushed[0]
    (row,) = await rows("kind = 'plan_checkin'")
    assert "kWh" not in (row["body"] or "")


def proposal_ready(uid, *, kind="start_plan"):
    return {
        "event_id": str(uuid.uuid4()),
        "user_id": str(uid),
        "home_id": str(HOME),
        "conversation_id": str(uuid.uuid4()),
        "action_id": str(uuid.uuid4()),
        "kind": kind,
    }


async def test_a_prepared_proposal_pushes_once_and_opens_its_conversation(
    world, client, as_user, monkeypatch, tmp_path
):
    uid = await one_member(world, consent=False)
    await _add_device(uid, "tok-w")
    monkeypatch.setattr(settings, "fcm_project_id", "wattprint-8de4f")
    monkeypatch.setattr(settings, "fcm_credentials_file", str(_write_adc(tmp_path)))
    pushed = []

    async def fake_push(tok, title, body, data):
        pushed.append((title, body, data))
        return "ok"

    monkeypatch.setattr(sender, "send_push", fake_push)
    ev = proposal_ready(uid)
    for _ in range(2):
        await receive(ev, consumers.on_proposal_ready, "notification.wappi")
    await receive(checkin(uid, uuid.uuid4()), consumers.on_plan_checkin, "notification.plans")
    await sender.run_once(NOW)

    wappi = [(t, b, d) for t, b, d in pushed if d["target"] == "wappi"]
    assert len(wappi) == 1 and wappi[0][0] and wappi[0][1]
    assert wappi[0][2]["conversation_id"] == ev["conversation_id"]
    got = (await client.get("/api/v1/notifications", headers=as_user(uid))).json()
    by_kind = {g["kind"]: g for g in got}
    assert by_kind["wappi"]["target"] == "wappi"
    assert by_kind["wappi"]["conversation_id"] == ev["conversation_id"]
    assert by_kind["plan_checkin"]["conversation_id"] is None
