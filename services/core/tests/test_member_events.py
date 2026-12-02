"""Core without the account tables: identity from headers, the membership client that fails
closed, the internal routes the account service calls, and the member events and their consumers."""

import json
import uuid

import httpx
from sqlalchemy import text
from wattprint_common import events

from app import consumers
from app.common import membership
from app.database import SessionLocal

SVC = {"x-service-key": "svc-key"}


async def test_a_home_route_without_gateway_headers_is_401(client):
    r = await client.get("/api/v1/homes/current", headers={})
    assert (r.status_code, r.json()["code"]) == (401, "invalid_credentials")


async def test_the_membership_route_answers_role_and_detail_or_404(client, make_member):
    owner = await make_member("owner")
    url = f"/api/v1/internal/users/{owner.user_id}/membership"
    r = await client.get(url, params={"home_id": str(owner.home_id)}, headers=SVC)
    assert r.json()["role"] == "owner" and r.json()["home_id"] == str(owner.home_id)
    r = await client.get(url, params={"home_id": str(uuid.uuid4())}, headers=SVC)
    assert r.status_code == 404
    assert (await client.get(url)).status_code == 403  # no service key


async def test_the_home_profile_route_has_ai_detail_and_needs_the_service_key(client, make_member):
    owner = await make_member("owner", ai_detail="hourly")
    r = await client.get(f"/api/v1/internal/homes/{owner.home_id}", headers=SVC)
    assert (r.status_code, r.json()["ai_detail_effective"]) == (200, "hourly")
    assert (
        await client.get(f"/api/v1/internal/homes/{uuid.uuid4()}", headers=SVC)
    ).status_code == 404
    assert (await client.get(f"/api/v1/internal/homes/{owner.home_id}")).status_code == 403


async def test_membership_client_fails_closed_and_caches(monkeypatch):
    calls = []
    state = {"up": False}

    def handle(request: httpx.Request):
        calls.append(request.url.path)
        if not state["up"]:
            raise httpx.ConnectError("down")
        return httpx.Response(200, json={"role": "member", "detail": "hourly", "home_id": "x"})

    monkeypatch.setattr(membership, "transport", httpx.MockTransport(handle))
    membership.reset()
    home, user = uuid.uuid4(), uuid.uuid4()
    assert await membership.detail(home, user) == "daily"  # down: days only
    assert await membership.owners(home) == []
    state["up"] = True
    membership._client = None  # a fresh breaker: only the answers matter here
    assert await membership.detail(home, user) == "hourly"
    n = len(calls)
    assert await membership.detail(home, user) == "hourly"
    assert len(calls) == n  # cached


async def test_removing_a_member_emits_one_event_and_the_consumers_act_once(client, make_member):
    owner = await make_member("owner")
    member = await make_member("member", home_id=owner.home_id)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u)"),
            {"h": owner.home_id, "u": member.user_id},
        )
        await s.execute(
            text("DELETE FROM public.tb_outbox WHERE routing_key LIKE 'account.member.%'")
        )

    r = await client.delete(
        f"/api/v1/homes/current/members/{member.user_id}", headers=owner.headers
    )
    assert r.status_code == 204, r.text
    async with SessionLocal() as s:
        rows = (
            await s.execute(
                text(
                    "SELECT payload::text AS p FROM public.tb_outbox "
                    "WHERE routing_key = 'account.member.removed'"
                )
            )
        ).all()
    (body,) = [json.loads(x.p) for x in rows]
    assert (body["home_id"], body["user_id"]) == (str(owner.home_id), str(member.user_id))

    async def chats() -> int:
        async with SessionLocal() as s:
            return await s.scalar(
                text("SELECT count(*) FROM ai.ai_conversation WHERE user_id = :u"),
                {"u": member.user_id},
            )

    assert await chats() == 1  # nothing is deleted in the request itself
    first = await events.handle_message(
        SessionLocal, consumers.COPILOT, uuid.UUID(body["event_id"]), body, consumers.copilot_member
    )
    assert (first, await chats()) == ("done", 0)
    async with SessionLocal() as s, s.begin():  # a second delivery must not act again
        await s.execute(
            text("INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u)"),
            {"h": owner.home_id, "u": member.user_id},
        )
    again = await events.handle_message(
        SessionLocal, consumers.COPILOT, uuid.UUID(body["event_id"]), body, consumers.copilot_member
    )
    assert (again, await chats()) == ("duplicate", 1)
