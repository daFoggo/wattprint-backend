"""Background tasks of the notification service: sender, weekly scheduler, three consumers."""

import asyncio
import logging

from wattprint_common import events

from notification_service.settings import settings

from .database import SessionLocal
from .services import consumers, sender, weekly

log = logging.getLogger("notification.worker")
MAX_BACKOFF_S = 30


async def _consume_forever(spec: tuple[str, tuple[str, ...]], handler) -> None:
    """A broker that is down delays the consumer, never the service."""
    name, keys = spec
    delay = 1.0
    while True:
        try:
            await events.consume(settings.rabbitmq_url, SessionLocal, name, keys, handler)
        except Exception as e:
            log.warning("consumer %s down (%s), retrying in %.0f s", name, type(e).__name__, delay)
        await asyncio.sleep(delay)
        delay = min(delay * 2, MAX_BACKOFF_S)


def start() -> list[asyncio.Task]:
    tasks = [asyncio.create_task(sender.run_forever()), asyncio.create_task(weekly.run_forever())]
    if settings.rabbitmq_url:
        for spec, handler in (
            (consumers.ALERTS, consumers.on_alert),
            (consumers.OPS, consumers.on_ops),
            (consumers.GUEST, consumers.on_guest),
            (consumers.PLANS, consumers.on_plan_checkin),
            (consumers.WAPPI, consumers.on_proposal_ready),
        ):
            tasks.append(asyncio.create_task(_consume_forever(spec, handler)))
    return tasks


async def stop(tasks: list[asyncio.Task]) -> None:
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
