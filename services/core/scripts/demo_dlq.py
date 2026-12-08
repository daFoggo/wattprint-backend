"""Dead-letter demo: a poison message goes through the real consumer's queue into '<queue>.dlq'.

Steps, each printed: (1) queue depths and delivery counter before; (2) publish a message whose body
is not JSON, to the events exchange with the demo-only key `demo.dlq` (bound to the queue for the
run, so x-death keeps a key the exchange routes and no other queue gets it); (3) the consumer fails
it and the broker redelivers it, 6 deliveries in all (wattprint_common.events: DELIVERY_LIMIT 5);
(4) the message lands in '<queue>.dlq'; (5) scripts.replay_dlq moves it back through the events
exchange to the queue, where the consumer fails it again (the count of deliveries rises). Deliveries
and depths come from RabbitMQ's management API (port 15672, same credentials as RABBITMQ_URL).

    docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq'
    docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq --cleanup'

`--cleanup` unbinds `demo.dlq` and removes any demo message (id `demo-dlq-*`) left in the queue or
its DLQ; messages of anyone else are put back.
"""

import argparse
import asyncio
import json
import sys
import time
import uuid
from urllib.parse import urlparse

import aio_pika
import httpx
from wattprint_common.events import DELIVERY_LIMIT, EXCHANGE, declare_queue

from app.config import settings

QUEUE = "core.energy.member"  # the real consumer of account.member.* (app/consumers.py)
DEMO_KEY = "demo.dlq"  # bound to QUEUE only while the demo runs; no publisher uses it
PREFIX = "demo-dlq-"


def poison_message(tag: str | None = None) -> aio_pika.Message:
    """A body the consumer cannot parse, so every delivery fails the same way."""
    return aio_pika.Message(
        b"{poison: not json",
        message_id=f"{PREFIX}{tag or uuid.uuid4().hex[:8]}",
        content_type="application/json",
        delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
    )


def delivered(info: dict) -> int:
    """Deliveries the broker has counted on a queue since it was declared."""
    return (info.get("message_stats") or {}).get("deliver", 0)


async def queue_info(http: httpx.AsyncClient, name: str) -> dict:
    return (await http.get(f"/api/queues/%2F/{name}")).json()


def depth(info: dict) -> int:
    """Messages waiting in a queue (not those handed to a consumer and not yet answered)."""
    return info.get("messages", 0)


async def bind_demo_key(ch, queue: str) -> None:
    """Bind the real queue to DEMO_KEY, so x-death keeps a key the events exchange routes."""
    await declare_queue(ch, queue, [DEMO_KEY])


async def run(url: str, queue: str, timeout_s: float) -> int:
    from scripts.replay_dlq import replay

    u = urlparse(url)
    dlq = f"{queue}.dlq"
    conn = await aio_pika.connect_robust(url)
    async with (
        conn,
        httpx.AsyncClient(
            base_url=f"http://{u.hostname}:15672",
            auth=(u.username or "guest", u.password or "guest"),
        ) as http,
    ):
        ch = await conn.channel()
        await bind_demo_key(ch, queue)
        info, dead = await queue_info(http, queue), await queue_info(http, dlq)
        base = delivered(info)
        print(f"1. before: {queue}={depth(info)} {dlq}={depth(dead)}")
        message = poison_message()
        events = await ch.get_exchange(EXCHANGE)
        await events.publish(message, DEMO_KEY)
        print(f"2. published {message.message_id} to the events exchange, key {DEMO_KEY}")
        seen, end = 0, time.monotonic() + timeout_s
        while time.monotonic() < end:
            info, dead = await queue_info(http, queue), await queue_info(http, dlq)
            if (count := delivered(info) - base) != seen:
                seen = count
                print(f"3. delivery {seen} of {DELIVERY_LIMIT + 1}: the consumer failed it")
            if depth(dead):
                break
            await asyncio.sleep(0.5)
        else:
            print(f"timeout: nothing in {dlq} after {timeout_s:.0f} s (is the consumer running?)")
            return 1
        print(f"4. dead-lettered after {seen} delivery(ies): {dlq}={depth(dead)}")
        n = await replay(url, queue)
        print(f"5. replay_dlq moved {n} message(s) back to the events exchange, key {DEMO_KEY}")
        again, end = 0, time.monotonic() + timeout_s
        while time.monotonic() < end:  # the management API refreshes its numbers every few seconds
            info, dead = await queue_info(http, queue), await queue_info(http, dlq)
            if (again := delivered(info) - base - seen) > 0:
                break
            await asyncio.sleep(0.5)
        print(
            f"   {queue} delivered it {again} more time(s): the consumer fails it again, "
            f"so it returns to {dlq} after {DELIVERY_LIMIT + 1} deliveries"
        )
        print("   run --cleanup to remove it and the demo binding")
    return 0


async def cleanup(url: str, queue: str) -> int:
    gone = 0
    conn = await aio_pika.connect_robust(url)
    async with conn:
        ch = await conn.channel()
        await (await ch.get_queue(queue)).unbind(await ch.get_exchange(EXCHANGE), DEMO_KEY)
        for name in (queue, f"{queue}.dlq"):
            q = await ch.get_queue(name)
            keep = []
            while (m := await q.get(fail=False)) is not None:
                if (m.message_id or "").startswith(PREFIX):
                    await m.ack()
                    gone += 1
                else:
                    keep.append(m)
            for m in keep:
                await m.nack(requeue=True)
    return gone


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", default=QUEUE)
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--cleanup", action="store_true", help="remove demo messages and stop")
    a = ap.parse_args()
    if not settings.rabbitmq_url:
        sys.exit("set RABBITMQ_URL (run this in the api container)")
    if a.cleanup:
        print(json.dumps({"removed": asyncio.run(cleanup(settings.rabbitmq_url, a.queue))}))
    else:
        sys.exit(asyncio.run(run(settings.rabbitmq_url, a.queue, a.timeout)))
