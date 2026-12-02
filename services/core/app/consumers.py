"""Core's consumers of the account service's member events (idempotent through the inbox).

Both events carry home_id and user_id; `account.member.changed` also carries the new detail and is
only sent when it dropped to daily, so a body with "detail" is that event and one without it is
`account.member.removed`.
"""

import asyncio
import contextlib
import logging
import uuid

from wattprint_common import events

from .config import settings
from .database import SessionLocal
from .modules.copilot.api import delete_all_conversations
from .modules.insight.api import forget_fine_watches, forget_member

log = logging.getLogger("core.consumers")
KEYS = ("account.member.changed", "account.member.removed")
ENERGY = "core.energy.member"
COPILOT = "core.copilot.member"
MAX_BACKOFF_S = 30


async def energy_member(s, body: dict) -> None:
    forget = forget_fine_watches if "detail" in body else forget_member
    await forget(s, uuid.UUID(body["user_id"]), uuid.UUID(body["home_id"]))


async def copilot_member(s, body: dict) -> None:
    # Their old answers here may name hours: they go, as on removal. Commits with the inbox row.
    await delete_all_conversations(s, uuid.UUID(body["user_id"]), uuid.UUID(body["home_id"]))


async def _forever(name: str, handler) -> None:
    """A broker that is down delays the consumer, never the service."""
    delay = 1.0
    while True:
        try:
            await events.consume(settings.rabbitmq_url, SessionLocal, name, KEYS, handler)
        except Exception as e:
            log.warning("consumer %s down (%s), retrying in %.0f s", name, type(e).__name__, delay)
        await asyncio.sleep(delay)
        delay = min(delay * 2, MAX_BACKOFF_S)


@contextlib.asynccontextmanager
async def running():
    tasks = (
        [
            asyncio.create_task(_forever(name, handler))
            for name, handler in ((ENERGY, energy_member), (COPILOT, copilot_member))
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
