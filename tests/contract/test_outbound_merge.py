"""The account service's merged outbound log lists what notification sent about a user."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from wattprint_common import events, runtime

from account_service.main import app as account
from account_service.services import clients as auth_clients
from account_service.settings import settings
from notification_service.database import SessionLocal
from notification_service.services import consumers, sender
from notification_service.settings import settings as notification_settings


@pytest.fixture
async def client():  # the account service, not the notification service served here
    async with AsyncClient(transport=ASGITransport(app=account), base_url="http://test") as c:
        yield c


async def test_a_shared_thumbs_down_shows_in_my_outbound_log(client, make_member, monkeypatch):
    from notification_service.main import app as notification

    for s in (settings, notification_settings):  # two processes in production, one here
        monkeypatch.setattr(s, "internal_service_key", "svc-key")
    monkeypatch.setattr(notification_settings, "feedback_telegram_token", "T")
    monkeypatch.setattr(notification_settings, "feedback_telegram_chat", "42")
    monkeypatch.setattr(
        sender, "_transport", httpx.MockTransport(lambda r: httpx.Response(200, json={}))
    )
    monkeypatch.setattr(auth_clients, "_made", {})
    monkeypatch.setattr(auth_clients, "_transport", ASGITransport(app=notification))
    from account_service.database import get_session as account_session
    from app.config import settings as core_settings
    from app.database import get_session as core_session
    from app.main import app as core
    from copilot_service.database import get_session as copilot_session
    from copilot_service.main import app as copilot
    from copilot_service.settings import settings as copilot_settings

    # One person's rows live in core's test database here (make_member): account reads them there.
    monkeypatch.setitem(account.dependency_overrides, account_session, core_session)
    monkeypatch.setitem(copilot.dependency_overrides, copilot_session, core_session)

    for s in (core_settings, copilot_settings):
        monkeypatch.setattr(s, "internal_service_key", "svc-key")
    monkeypatch.setattr(auth_clients, "_energy_transport", ASGITransport(app=core))
    monkeypatch.setattr(auth_clients, "_copilot_transport", ASGITransport(app=copilot))
    me = await make_member("owner")
    fb = {
        "event_id": str(uuid.uuid4()),
        "message_id": "m1",
        "share_content": True,
        "question": "Q?",
        "answer": "A!",
        "user_id": str(me.user_id),
        "home_id": str(me.home_id),
        "data": ["rating", "question", "answer"],
    }
    with monkeypatch.context() as m:  # the notification half writes through its own runtime
        m.setattr(runtime, "settings", notification_settings)
        m.setattr(runtime, "session_factory", SessionLocal)
        await events.handle_message(
            SessionLocal, "notification.ops", uuid.UUID(fb["event_id"]), fb, consumers.on_ops
        )
        await sender.run_once(datetime.now(UTC) + timedelta(minutes=1))
    headers = {"X-Gateway-Key": "gw-test-key", "X-Account-Id": str(me.user_id)}
    r = await client.get("/api/v1/users/me/outbound", headers=headers)
    assert r.status_code == 200 and "x-missing-services" not in r.headers
    assert [(x["party"], x["purpose"], x["data"]) for x in r.json()] == [
        ("telegram", "feedback", ["rating", "question", "answer"])
    ]
