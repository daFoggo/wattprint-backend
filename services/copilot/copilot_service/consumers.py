"""Copilot's consumers of the account service's member and guest events (idempotent through the
inbox).

`energy.alert.opened` of a money watch prepares a proposal (services/proactive.py).

`account.guest.expired` carries user_id: the guest's conversations go, as in an account erase.
The member events carry home_id and user_id (`account.member.changed` when the detail dropped to
daily, `account.member.removed`): their old answers here may name hours, so they go.

The queue names keep their `core.copilot.*` spelling: a new name would leave the old queue (and
its inbox rows) behind, with events still arriving in it.
"""

import asyncio
import contextlib
import logging
import uuid

from sqlalchemy import text
from wattprint_common import events

from copilot_service.database import SessionLocal
from copilot_service.services import delete_all_conversations, proactive
from copilot_service.settings import settings

log = logging.getLogger("copilot.consumers")
KEYS = ("account.member.changed", "account.member.removed")
GUEST_KEYS = ("account.guest.expired",)
COPILOT = "core.copilot.member"
COPILOT_GUEST = "core.copilot.guest"
PROACTIVE = "copilot.proactive"
PROACTIVE_KEYS = ("energy.alert.opened",)
MAX_BACKOFF_S = 30


async def copilot_member(s, body: dict) -> None:
    # Commits with the inbox row.
    await delete_all_conversations(s, uuid.UUID(body["user_id"]), uuid.UUID(body["home_id"]))


async def copilot_guest(s, body: dict) -> None:
    user_id = uuid.UUID(body["user_id"])
    await s.execute(text("DELETE FROM public.tb_outbound_log WHERE user_id = :u"), {"u": user_id})
    await delete_all_conversations(s, user_id)  # commits with the inbox row


async def proactive_alert(s, body: dict) -> None:
    await proactive.on_alert(s, body)  # its card commits with the inbox row


async def _forever(name: str, keys, handler) -> None:
    """A broker that is down delays the consumer, never the service."""
    delay = 1.0
    while True:
        try:
            await events.consume(settings.rabbitmq_url, SessionLocal, name, keys, handler)
        except Exception as e:
            log.warning("consumer %s down (%s), retrying in %.0f s", name, type(e).__name__, delay)
        await asyncio.sleep(delay)
        delay = min(delay * 2, MAX_BACKOFF_S)


@contextlib.asynccontextmanager
async def running():
    tasks = (
        [
            asyncio.create_task(_forever(name, keys, handler))
            for name, keys, handler in (
                (COPILOT, KEYS, copilot_member),
                (COPILOT_GUEST, GUEST_KEYS, copilot_guest),
                (PROACTIVE, PROACTIVE_KEYS, proactive_alert),
            )
        ]
        if settings.rabbitmq_url
        else []
    )
    try:
        yield
    finally:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
