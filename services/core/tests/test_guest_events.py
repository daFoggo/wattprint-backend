"""account.guest.expired: core's consumer erases that user's energy data, once (inbox)."""

import uuid

from sqlalchemy import text
from wattprint_common import events

from app import consumers
from app.database import SessionLocal

WATCHES = "SELECT count(*) FROM public.tb_watch WHERE user_id = :u"


async def scalar(sql, u):
    async with SessionLocal() as s:
        return await s.scalar(text(sql), {"u": u})


async def test_a_guest_expiry_erases_energy_data_once(make_member):
    guest, other = await make_member(), await make_member()
    for m in (guest, other):
        async with SessionLocal() as s, s.begin():
            p = {"u": m.user_id, "h": m.home_id}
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
        return await events.handle_message(
            SessionLocal,
            consumers.ENERGY_GUEST,
            uuid.UUID(body["event_id"]),
            body,
            consumers.energy_guest,
        )

    assert await deliver() == "done"
    assert await deliver() == "duplicate"
    assert (await scalar(WATCHES, guest.user_id), await scalar(WATCHES, other.user_id)) == (0, 1)
