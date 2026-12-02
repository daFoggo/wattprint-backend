"""account.guest.expired: core's two consumers erase that user, once (through the inbox)."""

import uuid

from sqlalchemy import text
from wattprint_common import events

from app import consumers
from app.database import SessionLocal

CHATS = "SELECT count(*) FROM ai.ai_conversation WHERE user_id = :u"
LOG = "SELECT count(*) FROM public.tb_outbound_log WHERE user_id = :u"
WATCHES = "SELECT count(*) FROM public.tb_watch WHERE user_id = :u"


async def scalar(sql, u):
    async with SessionLocal() as s:
        return await s.scalar(text(sql), {"u": u})


async def test_a_guest_expiry_erases_energy_and_copilot_data_once(make_member):
    guest, other = await make_member(), await make_member()
    for m in (guest, other):
        async with SessionLocal() as s, s.begin():
            p = {"u": m.user_id, "h": m.home_id}
            await s.execute(
                text("INSERT INTO ai.ai_conversation (home_id, user_id) VALUES (:h, :u)"), p
            )
            await s.execute(
                text(
                    "INSERT INTO public.tb_outbound_log (user_id, party, purpose, data) "
                    "VALUES (:u, 'llm', 'wappi', ARRAY['x'])"
                ),
                p,
            )
            await s.execute(
                text(
                    "INSERT INTO public.tb_watch (user_id, home_id, metric, label, op, threshold, "
                    "every_s, ends_at) VALUES (:u, :h, 'bill_vnd', 'w', 'gt', 1, 3600, "
                    "now() + interval '1 day')"
                ),
                p,
            )
    body = {"event_id": str(uuid.uuid4()), "user_id": str(guest.user_id)}

    async def deliver():
        return [
            await events.handle_message(
                SessionLocal, name, uuid.UUID(body["event_id"]), body, handler
            )
            for name, handler in (
                (consumers.ENERGY_GUEST, consumers.energy_guest),
                (consumers.COPILOT_GUEST, consumers.copilot_guest),
            )
        ]

    assert await deliver() == ["done", "done"]
    assert await deliver() == ["duplicate", "duplicate"]
    for sql in (CHATS, LOG, WATCHES):
        assert (await scalar(sql, guest.user_id), await scalar(sql, other.user_id)) == (0, 1)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("DELETE FROM public.tb_outbound_log WHERE user_id = :u"), {"u": other.user_id}
        )
