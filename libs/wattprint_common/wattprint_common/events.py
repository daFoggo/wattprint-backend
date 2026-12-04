"""Events on RabbitMQ: transactional outbox (sender) and idempotent inbox (receiver).

Sender: emit() writes tb_outbox in the caller's transaction; run_outbox() publishes the rows.
Receiver: consume() hands each message to handle_message(), which records (consumer, event_id)
in tb_processed_message in the same transaction as the handler's effect.
Delivery is at least once; the inbox makes the effect happen once
(docs/system/architecture/target.md, 5).
"""

import asyncio
import contextlib
import json
import logging
import time
import uuid
from collections.abc import Awaitable, Callable, Iterable
from datetime import UTC, datetime
from typing import Protocol

import aio_pika
from aio_pika import DeliveryMode, ExchangeType, Message
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

log = logging.getLogger(__name__)

EXCHANGE = "wattprint.events"
DLX = "wattprint.dlx"
DELIVERY_LIMIT = 5
CONNECT_TIMEOUT_S = 5
OUTBOX_KEEP_DAYS = 7

Handler = Callable[[AsyncSession, dict], Awaitable[None]]


class Broker(Protocol):
    async def publish(self, routing_key: str, body: bytes, message_id: str) -> None: ...


async def emit(session: AsyncSession, routing_key: str, payload: dict) -> uuid.UUID:
    """Queue an event in the caller's transaction; the caller commits (or rolls it back)."""
    event_id = uuid.uuid4()
    body = {**payload, "event_id": str(event_id), "ts": datetime.now(UTC).isoformat()}
    await session.execute(
        text(
            "INSERT INTO public.tb_outbox (id, routing_key, payload) "
            "VALUES (:id, :rk, CAST(:p AS jsonb))"
        ),
        {"id": event_id, "rk": routing_key, "p": json.dumps(body, default=str)},
    )
    return event_id


class RabbitBroker:
    """Publishes to the topic exchange with publisher confirms and persistent messages."""

    def __init__(self, url: str):
        self.url = url
        self._conn = None
        self._exchange = None

    async def _get_exchange(self):
        if self._exchange is None:
            self._conn = await aio_pika.connect_robust(self.url, timeout=CONNECT_TIMEOUT_S)
            channel = await self._conn.channel(publisher_confirms=True)
            await channel.declare_exchange(DLX, ExchangeType.DIRECT, durable=True)
            self._exchange = await channel.declare_exchange(
                EXCHANGE, ExchangeType.TOPIC, durable=True
            )
        return self._exchange

    async def publish(self, routing_key: str, body: bytes, message_id: str) -> None:
        exchange = await self._get_exchange()
        message = Message(
            body,
            message_id=message_id,
            delivery_mode=DeliveryMode.PERSISTENT,
            content_type="application/json",
        )
        # shortcut: no mandatory flag, an event with no bound queue is dropped by the broker;
        # fine while consumers declare their queues before the first emit, revisit if events
        # may precede their consumers.
        await exchange.publish(message, routing_key, timeout=CONNECT_TIMEOUT_S)

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = self._exchange = None


async def drain_outbox(
    session_factory: async_sessionmaker[AsyncSession], broker: Broker, batch: int = 100
) -> int:
    """Publish up to `batch` unpublished rows, oldest first; returns how many went out.

    A broker error stops the batch and leaves the rest unpublished for the next drain.
    shortcut: created_at is the transaction start, so two concurrent transactions can commit
    out of order; consumers must not rely on global ordering. If the commit below fails after
    a publish, that row goes out again: the inbox absorbs it.
    """
    sent = 0
    async with session_factory() as s:
        rows = (
            await s.execute(
                text(
                    "SELECT id, routing_key, payload::text AS payload FROM public.tb_outbox "
                    "WHERE published_at IS NULL ORDER BY created_at, id LIMIT :n "
                    "FOR UPDATE SKIP LOCKED"
                ),
                {"n": batch},
            )
        ).all()
        try:
            for row in rows:
                await broker.publish(row.routing_key, row.payload.encode(), str(row.id))
                await s.execute(
                    text("UPDATE public.tb_outbox SET published_at = now() WHERE id = :id"),
                    {"id": row.id},
                )
                sent += 1
        except Exception:
            log.warning("outbox publish failed after %d of %d rows", sent, len(rows), exc_info=True)
        await s.commit()
    return sent


async def prune_outbox(session_factory: async_sessionmaker[AsyncSession]) -> int:
    """Delete rows published more than OUTBOX_KEEP_DAYS ago; unpublished rows always stay."""
    async with session_factory() as s, s.begin():
        done = await s.execute(
            text(
                "DELETE FROM public.tb_outbox "
                "WHERE published_at < now() - make_interval(days => :d)"
            ),
            {"d": OUTBOX_KEEP_DAYS},
        )
    return done.rowcount


async def run_outbox(
    session_factory: async_sessionmaker[AsyncSession], broker: Broker, interval_s: float = 1.0
) -> None:
    """Drain forever, pruning once an hour; sleeps only when a pass sent nothing. Never returns,
    cancel it to stop."""
    prune_at = 0.0
    while True:
        try:
            if time.monotonic() >= prune_at:
                prune_at = time.monotonic() + 3600
                await prune_outbox(session_factory)
            sent = await drain_outbox(session_factory, broker)
        except Exception:
            log.exception("outbox drain failed")
            sent = 0
        if sent == 0:
            await asyncio.sleep(interval_s)


@contextlib.asynccontextmanager
async def outbox_running(
    session_factory: async_sessionmaker[AsyncSession], url: str, broker_factory=RabbitBroker
):
    """Run the drain loop in the background while the body runs; nothing happens without a URL.
    A broker outage never reaches the caller: rows stay in tb_outbox until it is back."""
    if not url:
        yield
        return
    broker = broker_factory(url)
    task = asyncio.create_task(run_outbox(session_factory, broker))
    try:
        yield
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
        await broker.close()


async def declare_queue(channel, name: str, binding_keys: Iterable[str]):
    """The consumer's quorum queue (5 deliveries, then dead-lettered) and its '<name>.dlq'."""
    dlx = await channel.declare_exchange(DLX, ExchangeType.DIRECT, durable=True)
    exchange = await channel.declare_exchange(EXCHANGE, ExchangeType.TOPIC, durable=True)
    queue = await channel.declare_queue(
        name,
        durable=True,
        arguments={
            "x-queue-type": "quorum",
            "x-delivery-limit": DELIVERY_LIMIT,
            "x-dead-letter-exchange": DLX,
            "x-dead-letter-routing-key": name,
        },
    )
    for key in binding_keys:
        await queue.bind(exchange, key)
    dlq = await channel.declare_queue(
        f"{name}.dlq", durable=True, arguments={"x-queue-type": "quorum"}
    )
    await dlq.bind(dlx, name)
    return queue


async def handle_message(
    session_factory: async_sessionmaker[AsyncSession],
    consumer: str,
    event_id: uuid.UUID,
    body: dict,
    handler: Handler,
) -> str:
    """Run `handler` once per (consumer, event_id): 'done', or 'duplicate' when seen before.

    The inbox row and the handler's writes share one transaction: an exception rolls both back
    and propagates, so a redelivery runs the handler again.
    """
    async with session_factory() as s:
        inserted = await s.scalar(
            text(
                "INSERT INTO public.tb_processed_message (consumer, event_id) "
                "VALUES (:c, :e) ON CONFLICT DO NOTHING RETURNING 1"
            ),
            {"c": consumer, "e": event_id},
        )
        if not inserted:
            return "duplicate"
        await handler(s, body)
        await s.commit()
        return "done"


async def consume(
    url: str,
    session_factory: async_sessionmaker[AsyncSession],
    consumer: str,
    binding_keys: Iterable[str],
    handler: Handler,
) -> None:
    """Serve the consumer's queue until cancelled. Ack on success or duplicate; on an error
    reject with requeue, so the broker counts deliveries and dead-letters the message once it
    has been redelivered DELIVERY_LIMIT times (6 deliveries in all).

    Measured on RabbitMQ 4.4.1: basic.nack(requeue=True) is NOT counted against the delivery
    limit (the message loops forever); basic.reject(requeue=True) is.

    shortcut: one message at a time per consumer; add concurrency when a handler is slow.
    """
    connection = await aio_pika.connect_robust(url, timeout=CONNECT_TIMEOUT_S)
    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        queue = await declare_queue(channel, consumer, binding_keys)
        async with queue.iterator() as messages:
            async for message in messages:
                try:
                    body = json.loads(message.body)
                    await handle_message(
                        session_factory, consumer, uuid.UUID(body["event_id"]), body, handler
                    )
                except Exception:
                    log.exception(
                        "handler failed: consumer=%s message=%s", consumer, message.message_id
                    )
                    await message.reject(requeue=True)
                else:
                    await message.ack()
