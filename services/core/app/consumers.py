"""Core's (energy side) consumers of the account service's member and guest events (idempotent
through the inbox); copilot's own are in copilot_service/consumers.py.

`account.guest.expired` carries user_id: the guest's data goes, as in an account erase (a guest has
no home of their own, so owner_alone is false).

The member events carry home_id and user_id; `account.member.changed` also carries the new detail
and is only sent when it dropped to daily, so a body with "detail" is that event and one without
it is `account.member.removed`.
"""

import asyncio
import contextlib
import logging
import uuid

from wattprint_common import events

from .config import settings
from .database import SessionLocal
from .modules.insight.api import forget_fine_watches, forget_member, forget_user

log = logging.getLogger("core.consumers")
KEYS = ("account.member.changed", "account.member.removed")
GUEST_KEYS = ("account.guest.expired",)
ENERGY = "core.energy.member"
ENERGY_GUEST = "core.energy.guest"
MAX_BACKOFF_S = 30


async def energy_member(s, body: dict) -> None:
    forget = forget_fine_watches if "detail" in body else forget_member
    await forget(s, uuid.UUID(body["user_id"]), uuid.UUID(body["home_id"]))


async def energy_guest(s, body: dict) -> None:
    await forget_user(s, uuid.UUID(body["user_id"]))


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
                (ENERGY, KEYS, energy_member),
                (ENERGY_GUEST, GUEST_KEYS, energy_guest),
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
