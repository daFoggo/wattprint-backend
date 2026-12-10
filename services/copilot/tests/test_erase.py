"""Copilot's erase (M3.2), the account events its consumers act on (M3.4) and its upkeep job."""

import json
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text
from wattprint_common import events
from wattprint_common.events import emit

from copilot_service import consumers
from copilot_service.database import SessionLocal
from copilot_service.services import upkeep
from copilot_service.settings import settings

SVC = {"x-service-key": "svc-key"}
ERASE = "/api/v1/internal/users/{}/erase"
CHATS = "SELECT count(*) FROM ai.ai_conversation WHERE user_id = :u"
LOG = "SELECT count(*) FROM public.tb_outbound_log WHERE user_id = :u"


async def scalar(sql: str, **params):
    async with SessionLocal() as s:
        return await s.scalar(text(sql), params)


async def run(sql: str, **params):
    async with SessionLocal() as s, s.begin():
        result = await s.execute(text(sql), params)
        return result.scalar() if result.returns_rows else None


def erase(client, user_id, key=None, *, headers=SVC):
    headers = dict(headers) | ({"idempotency-key": key} if key else {})
    return client.post(ERASE.format(user_id), headers=headers, json={"owner_alone": False})


async def conversation(user_id, home_id):
    c = await run(
        "INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u) RETURNING id",
        h=home_id,
        u=user_id,
    )
    await run(
        "INSERT INTO ai.ai_message (conversation_id, role, content) VALUES (:c, 'user', 'hi')",
        c=c,
    )


async def outbound_row(user_id):
    await run(
        "INSERT INTO public.tb_outbound_log (user_id, party, purpose, data) "
        "VALUES (:u, 'llm', 'wappi', ARRAY['x'])",
        u=user_id,
    )


async def test_a_call_needs_the_service_key_and_an_idempotency_key(client):
    user = uuid.uuid4()
    assert (await erase(client, user, "k", headers={})).status_code == 403
    assert (await erase(client, user, None)).status_code == 422


async def test_erase_takes_every_home_of_the_user_and_their_outbound_log(client, make_member):
    me, other = await make_member(), await make_member()
    second_home = uuid.uuid4()
    for h in (me.home_id, second_home):
        await conversation(me.user_id, h)
    await conversation(other.user_id, other.home_id)
    for u in (me.user_id, other.user_id):
        await outbound_row(u)
    key = f"{uuid.uuid4()}:copilot"

    r = await erase(client, me.user_id, key)
    assert (r.status_code, r.json()) == (200, {"status": "done"})
    assert (await scalar(CHATS, u=me.user_id), await scalar(CHATS, u=other.user_id)) == (0, 1)
    msgs = (
        "SELECT count(*) FROM ai.ai_message m JOIN ai.ai_conversation c "
        "ON c.id = m.conversation_id WHERE c.user_id = :u"
    )
    assert await scalar(msgs, u=other.user_id) == 1
    assert (await scalar(LOG, u=me.user_id), await scalar(LOG, u=other.user_id)) == (0, 1)

    again = await erase(client, me.user_id, key)  # the same key: done once, answered again
    assert (again.status_code, again.json()) == (200, {"status": "done"})
    await run("DELETE FROM public.tb_outbound_log WHERE user_id = :u", u=other.user_id)


async def test_all_my_chats_go_at_once(client, make_member):
    me = await make_member("owner")
    other = await make_member("member", home_id=me.home_id)
    for user in (me, me, other):
        await conversation(user.user_id, me.home_id)
    r = await client.delete("/api/v1/copilot/conversations", headers=me.headers)
    assert r.status_code == 204
    assert (await scalar(CHATS, u=me.user_id), await scalar(CHATS, u=other.user_id)) == (0, 1)


async def test_removing_a_member_deletes_their_chats_there_once(make_member):
    owner = await make_member("owner")
    member = await make_member("member", home_id=owner.home_id)
    await conversation(member.user_id, owner.home_id)
    async with SessionLocal() as s, s.begin():  # what the account service does on a removal
        await s.execute(
            text("DELETE FROM public.tb_outbox WHERE routing_key LIKE 'account.member.%'")
        )
        await emit(
            s, "account.member.removed", {"home_id": owner.home_id, "user_id": member.user_id}
        )
    raw = await scalar(
        "SELECT payload::text FROM public.tb_outbox WHERE routing_key = 'account.member.removed'"
    )
    body = json.loads(raw)
    assert await scalar(CHATS, u=member.user_id) == 1  # nothing is deleted in the request itself

    async def deliver():
        return await events.handle_message(
            SessionLocal,
            consumers.COPILOT,
            uuid.UUID(body["event_id"]),
            body,
            consumers.copilot_member,
        )

    assert (await deliver(), await scalar(CHATS, u=member.user_id)) == ("done", 0)
    await conversation(member.user_id, owner.home_id)
    assert (await deliver(), await scalar(CHATS, u=member.user_id)) == ("duplicate", 1)


async def test_a_guest_expiry_erases_chats_and_outbound_log_once(make_member):
    guest, other = await make_member(), await make_member()
    for m in (guest, other):
        await conversation(m.user_id, m.home_id)
        await outbound_row(m.user_id)
    body = {"event_id": str(uuid.uuid4()), "user_id": str(guest.user_id)}

    async def deliver():
        return await events.handle_message(
            SessionLocal,
            consumers.COPILOT_GUEST,
            uuid.UUID(body["event_id"]),
            body,
            consumers.copilot_guest,
        )

    assert (await deliver(), await deliver()) == ("done", "duplicate")
    for sql in (CHATS, LOG):
        assert (await scalar(sql, u=guest.user_id), await scalar(sql, u=other.user_id)) == (0, 1)
    await run("DELETE FROM public.tb_outbound_log WHERE user_id = :u", u=other.user_id)


async def test_old_tool_calls_go_and_the_messages_stay(make_member, monkeypatch):
    m = await make_member("owner")
    now = datetime.now(UTC)
    conv = await run(
        "INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u) RETURNING id",
        h=m.home_id,
        u=m.user_id,
    )
    for days in (40, 1):
        msg = await run(
            "INSERT INTO ai.ai_message (conversation_id, role, content, created_at) "
            "VALUES (:c, 'assistant', 'a', :t) RETURNING id",
            c=conv,
            t=now - timedelta(days=days),
        )
        await run(
            "INSERT INTO ai.ai_tool_call (message_id, tool, ok) VALUES (:m, 't', true)", m=msg
        )
    calls = (
        "SELECT count(t.id) FROM ai.ai_message m LEFT JOIN ai.ai_tool_call t "
        "ON t.message_id = m.id WHERE m.conversation_id = :c"
    )
    messages = "SELECT count(*) FROM ai.ai_message WHERE conversation_id = :c"
    await upkeep.upkeep()  # retention_tiers is off: nothing goes
    assert await scalar(calls, c=conv) == 2
    monkeypatch.setattr(settings, "retention_tiers", True)
    await upkeep.upkeep()
    assert (await scalar(messages, c=conv), await scalar(calls, c=conv)) == (2, 1)


async def test_upkeep_keeps_the_outbound_log_for_90_days(make_member):
    m = await make_member()
    for days in (91, 89):
        await run(
            "INSERT INTO public.tb_outbound_log (user_id, party, purpose, data, created_at) "
            "VALUES (:u, 'llm', 'wappi', ARRAY['x'], :t)",
            u=m.user_id,
            t=datetime.now(UTC) - timedelta(days=days),
        )
    await upkeep.upkeep()  # runs with retention_tiers off too: the privacy page promises it
    assert await scalar(LOG, u=m.user_id) == 1
    await run("DELETE FROM public.tb_outbound_log WHERE user_id = :u", u=m.user_id)


async def test_outbound_lists_one_users_rows_for_the_service_key_only(client, make_member):
    me, other = await make_member("owner"), await make_member("owner")
    await outbound_row(me.user_id)
    await outbound_row(other.user_id)
    url = f"/api/v1/internal/outbound?user_id={me.user_id}"
    assert (await client.get(url)).status_code == 403
    r = await client.get(url, headers=SVC)
    assert r.status_code == 200 and len(r.json()) == 1
