"""Dead-letter demo: a poison message goes through the real consumer's queue into '<queue>.dlq'.

Steps, each printed: (1) queue depths and delivery counter before; (2) publish a message whose body
is not JSON, straight to the queue (default exchange, so no other consumer sees it); (3) the
consumer fails it and the broker redelivers it, 6 deliveries in all (wattprint_common.events:
DELIVERY_LIMIT 5); (4) the message lands in '<queue>.dlq'; (5) scripts.replay_dlq moves it back to
the events exchange. Deliveries and depths come from RabbitMQ's management API (port 15672, same
credentials as RABBITMQ_URL).

    docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq'
    docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq --cleanup'

`--cleanup` removes any demo message (id `demo-dlq-*`) left in the queue or its DLQ; messages of
anyone else are put back.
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
from wattprint_common.events import DELIVERY_LIMIT

from app.config import settings

QUEUE = "core.energy.member"  # the real consumer of account.member.* (app/consumers.py)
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
        info, dead = await queue_info(http, queue), await queue_info(http, dlq)
        base = delivered(info)
        print(f"1. before: {queue}={depth(info)} {dlq}={depth(dead)}")
        message = poison_message()
        await ch.default_exchange.publish(message, queue)
        print(f"2. published {message.message_id} to {queue}")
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
        print(f"5. replay_dlq moved {n} message(s) back to the events exchange")
        for _ in range(40):  # the management API refreshes its numbers every few seconds
            info, dead = await queue_info(http, queue), await queue_info(http, dlq)
            if not depth(dead):
                break
            await asyncio.sleep(0.5)
        print(f"   after: {queue}={depth(info)} {dlq}={depth(dead)}")
    return 0


async def cleanup(url: str, queue: str) -> int:
    gone = 0
    conn = await aio_pika.connect_robust(url)
    async with conn:
        ch = await conn.channel()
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
