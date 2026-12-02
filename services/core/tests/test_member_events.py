"""Core without the account tables: identity from headers, the membership client that fails
closed, the internal routes the account service calls, and the member events and their consumers."""

import json
import uuid

import httpx
from sqlalchemy import text
from wattprint_common import events
from wattprint_common.events import emit

from app import consumers
from app.common import membership
from app.database import SessionLocal

SVC = {"x-service-key": "svc-key"}


async def test_a_home_route_without_gateway_headers_is_401(client):
    r = await client.get("/api/v1/homes/current", headers={})
    assert (r.status_code, r.json()["code"]) == (401, "invalid_credentials")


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
            text(
                "INSERT INTO public.tb_savings_plan (user_id, home_id, start_on, end_on, "
                "model_version, forecast_kwh, actions) VALUES (:u, :h, current_date, "
                "current_date, 'v', 1, '[]'::jsonb)"
            ),
            {"h": owner.home_id, "u": member.user_id},
        )
        await s.execute(
            text("DELETE FROM public.tb_outbox WHERE routing_key LIKE 'account.member.%'")
        )

    async with SessionLocal() as s, s.begin():  # what the account service does on a removal
        await emit(
            s, "account.member.removed", {"home_id": owner.home_id, "user_id": member.user_id}
        )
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
                text("SELECT count(*) FROM public.tb_savings_plan WHERE user_id = :u"),
                {"u": member.user_id},
            )

    assert await chats() == 1  # nothing is deleted in the request itself
    first = await events.handle_message(
        SessionLocal, consumers.ENERGY, uuid.UUID(body["event_id"]), body, consumers.energy_member
    )
    assert (first, await chats()) == ("done", 0)
    async with SessionLocal() as s, s.begin():  # a second delivery must not act again
        await s.execute(
            text(
                "INSERT INTO public.tb_savings_plan (user_id, home_id, start_on, end_on, "
                "model_version, forecast_kwh, actions) VALUES (:u, :h, current_date, "
                "current_date, 'v', 1, '[]'::jsonb)"
            ),
            {"h": owner.home_id, "u": member.user_id},
        )
    again = await events.handle_message(
        SessionLocal, consumers.ENERGY, uuid.UUID(body["event_id"]), body, consumers.energy_member
    )
    assert (again, await chats()) == ("duplicate", 1)
