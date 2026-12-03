"""Outbox, inbox and RabbitMQ wiring of libs/wattprint_common/events.py (target.md, section 5).

The first group uses a FakeBroker and the real test database. TestRabbit needs the broker: it fails
(no silent skip) when RABBITMQ_URL is empty, as it is on a host shell; the compose api container
and the CI test job set it.
"""

import asyncio
import json
import uuid

import pytest
from aio_pika import connect_robust
from sqlalchemy import text
from wattprint_common import events

from app.config import settings
from scripts import replay_dlq


class FakeBroker:
    def __init__(self):
        self.sent: list[tuple[str, dict, str]] = []
        self.fail = False

    async def publish(self, routing_key: str, body: bytes, message_id: str) -> None:
        if self.fail:
            raise ConnectionError("broker down")
        self.sent.append((routing_key, json.loads(body), message_id))

    async def close(self) -> None:
        pass


@pytest.fixture
def sf():
    from app.database import SessionLocal

    return SessionLocal


@pytest.fixture(autouse=True)
async def clean_outbox(sf):
    async def wipe():
        async with sf() as s, s.begin():
            await s.execute(text("DELETE FROM public.tb_outbox"))

    await wipe()
    yield
    await wipe()


async def _emit_committed(sf, key, n=1):
    ids = []
    for i in range(n):
        async with sf() as s:
            ids.append(await events.emit(s, key, {"i": i}))
            await s.commit()
    return ids


async def _unpublished(sf) -> int:
    async with sf() as s:
        return await s.scalar(
            text("SELECT count(*) FROM public.tb_outbox WHERE published_at IS NULL")
        )


async def test_emit_in_rolled_back_transaction_leaves_no_row(sf):
    async with sf() as s:
        event_id = await events.emit(s, "t.rolled", {"a": 1})
        await s.rollback()
    async with sf() as s:
        n = await s.scalar(
            text("SELECT count(*) FROM public.tb_outbox WHERE id = :i"), {"i": event_id}
        )
    assert n == 0


async def test_emit_payload_carries_event_id_and_ts(sf):
    (event_id,) = await _emit_committed(sf, "t.shape")
    broker = FakeBroker()
    assert await events.drain_outbox(sf, broker) == 1
    key, body, message_id = broker.sent[0]
    assert key == "t.shape" and message_id == str(event_id)
    assert body["event_id"] == str(event_id) and body["ts"] and body["i"] == 0


async def test_drain_publishes_in_order_and_marks_published(sf):
    ids = await _emit_committed(sf, "t.order", 3)
    broker = FakeBroker()
    assert await events.drain_outbox(sf, broker) == 3
    assert [m for _, _, m in broker.sent] == [str(i) for i in ids]
    assert await _unpublished(sf) == 0
    assert await events.drain_outbox(sf, broker) == 0  # nothing is sent twice
    assert len(broker.sent) == 3


async def test_failing_broker_keeps_rows_and_a_later_drain_sends_them(sf):
    ids = await _emit_committed(sf, "t.fail", 3)
    broker = FakeBroker()
    broker.fail = True
    assert await events.drain_outbox(sf, broker) == 0  # logged, not raised
    assert await _unpublished(sf) == 3
    broker.fail = False
    assert await events.drain_outbox(sf, broker, batch=1) == 1  # already-published rows stay out
    assert await events.drain_outbox(sf, broker) == 2
    assert [m for _, _, m in broker.sent] == [str(i) for i in ids]


async def test_prune_drops_only_rows_published_long_ago(sf):
    old, new, unsent = await _emit_committed(sf, "t.prune", 3)
    async with sf() as s, s.begin():
        for event_id, days in ((old, 8), (new, 6)):
            await s.execute(
                text(
                    "UPDATE public.tb_outbox SET published_at = now() - make_interval(days => :d) "
                    "WHERE id = :i"
                ),
                {"d": days, "i": event_id},
            )
        await s.execute(text("UPDATE public.tb_outbox SET created_at = now() - interval '30 days'"))
    assert await events.prune_outbox(sf) == 1
    async with sf() as s:
        left = set(await s.scalars(text("SELECT id FROM public.tb_outbox")))
    assert left == {new, unsent}


async def test_handle_message_dedupes_per_consumer(sf):
    event_id = uuid.uuid4()
    calls = []

    async def handler(session, body):
        calls.append(body)

    for consumer, want in [("c.one", "done"), ("c.one", "duplicate"), ("c.two", "done")]:
        got = await events.handle_message(sf, consumer, event_id, {"k": 1}, handler)
        assert got == want
    assert len(calls) == 2


async def test_failing_handler_rolls_back_effect_and_inbox_row(sf):
    event_id = uuid.uuid4()
    key = f"t.effect.{event_id}"

    async def bad(session, body):
        await events.emit(session, key, {})
        raise RuntimeError("boom")

    async def good(session, body):
        await events.emit(session, key, {})

    with pytest.raises(RuntimeError):
        await events.handle_message(sf, "c.retry", event_id, {}, bad)
    async with sf() as s:
        assert (
            await s.scalar(
                text("SELECT count(*) FROM public.tb_outbox WHERE routing_key = :k"), {"k": key}
            )
            == 0
        )
        assert (
            await s.scalar(
                text("SELECT count(*) FROM public.tb_processed_message WHERE event_id = :e"),
                {"e": event_id},
            )
            == 0
        )
    assert await events.handle_message(sf, "c.retry", event_id, {}, good) == "done"
    async with sf() as s:
        assert (
            await s.scalar(
                text("SELECT count(*) FROM public.tb_outbox WHERE routing_key = :k"), {"k": key}
            )
            == 1
        )


async def _wait(cond, timeout=20.0):
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while loop.time() < end:
        if await cond():
            return True
        await asyncio.sleep(0.2)
    return False


async def test_outbox_running_drains_in_the_background_only_with_a_url(sf):
    (first,) = await _emit_committed(sf, "x.one")
    async with events.outbox_running(sf, ""):
        await asyncio.sleep(0.3)
    assert await _unpublished(sf) == 1  # no URL: no loop

    broker = FakeBroker()
    async with events.outbox_running(sf, "amqp://fake", lambda url: broker):
        for _ in range(30):
            if broker.sent:
                break
            await asyncio.sleep(0.1)
    assert [m[2] for m in broker.sent] == [str(first)] and await _unpublished(sf) == 0


async def test_a_broker_outage_keeps_the_row_and_the_loop_alive(sf):
    await _emit_committed(sf, "x.one")
    broker = FakeBroker()
    broker.fail = True
    async with events.outbox_running(sf, "amqp://fake", lambda url: broker):
        await asyncio.sleep(0.5)
        assert await _unpublished(sf) == 1
        broker.fail = False
        for _ in range(30):
            if broker.sent:
                break
            await asyncio.sleep(0.1)
    assert len(broker.sent) == 1


class TestRabbit:
    @pytest.fixture(autouse=True)
    async def broker(self):
        assert settings.rabbitmq_url, (
            "RABBITMQ_URL is empty: run these in the compose api container "
            "(docker compose exec -T api pytest tests/test_events.py) or set it, as CI does"
        )
        self.url = settings.rabbitmq_url
        self.queue = f"test.{uuid.uuid4().hex[:8]}"
        self.broker = events.RabbitBroker(self.url)
        self.conn = await connect_robust(self.url)
        self.ch = await self.conn.channel()
        yield
        for q in (self.queue, f"{self.queue}.dlq"):
            await self.ch.queue_delete(q)
        await self.broker.close()
        await self.conn.close()

    async def _publish(self, event_id, key="t.rabbit"):
        body = json.dumps({"event_id": str(event_id)}).encode()
        await self.broker.publish(key, body, str(event_id))

    async def test_same_event_twice_has_one_effect(self, sf):
        await events.declare_queue(self.ch, self.queue, ["t.rabbit"])
        seen = []

        async def handler(session, body):
            seen.append(body["event_id"])

        task = asyncio.create_task(events.consume(self.url, sf, self.queue, ["t.rabbit"], handler))
        first, second = uuid.uuid4(), uuid.uuid4()
        await self._publish(first)
        await self._publish(first)
        await self._publish(second)

        async def done():
            return len(seen) >= 2

        try:
            assert await _wait(done)
        finally:
            task.cancel()
        assert seen == [str(first), str(second)]

    async def test_always_failing_handler_reaches_dlq_and_replay_returns_it(self, sf):
        await events.declare_queue(self.ch, self.queue, ["t.rabbit"])
        attempts = []

        async def handler(session, body):
            attempts.append(1)
            raise RuntimeError("always")

        task = asyncio.create_task(events.consume(self.url, sf, self.queue, ["t.rabbit"], handler))
        event_id = uuid.uuid4()
        await self._publish(event_id)

        async def six_deliveries():
            return len(attempts) >= 6

        try:
            assert await _wait(six_deliveries)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await asyncio.sleep(0.5)
        assert len(attempts) == 6  # delivery limit 5 = five redeliveries after the first

        replayed = 0

        async def replay_once():
            nonlocal replayed
            replayed = await replay_dlq.replay(self.url, self.queue)
            return replayed

        assert await _wait(replay_once)  # the dead-lettering is asynchronous
        assert replayed == 1
        main = await self.ch.get_queue(self.queue)
        msg = None
        for _ in range(50):
            if msg := await main.get(fail=False):
                break
            await asyncio.sleep(0.2)
        assert msg is not None
        assert msg.message_id == str(event_id) and msg.routing_key == "t.rabbit"
        await msg.ack()

    async def test_unreachable_broker_keeps_outbox_rows(self, sf):
        await _emit_committed(sf, "t.down", 2)
        dead = events.RabbitBroker("amqp://guest:guest@127.0.0.1:1/")
        assert await events.drain_outbox(sf, dead) == 0
        assert await _unpublished(sf) == 2
