"""Move every message of '<queue>.dlq' back to the events exchange, with its original routing key.

Usage: python -m scripts.replay_dlq <queue>      (RABBITMQ_URL from the environment)
The message goes to every queue bound to that key, not only <queue>; the other consumers'
inbox drops it as a duplicate.
"""

import asyncio
import sys

import aio_pika
from wattprint_common.events import EXCHANGE, declare_queue

from app.config import settings


def original_key(message: aio_pika.abc.AbstractIncomingMessage, queue: str) -> str:
    """The key the publisher used: the first x-death entry of the dead-lettered message."""
    for death in message.headers.get("x-death") or []:
        if death.get("routing-keys"):
            return death["routing-keys"][0]
    return queue  # shortcut: a message without x-death falls back to the queue name


async def replay(url: str, queue: str) -> int:
    connection = await aio_pika.connect_robust(url)
    async with connection:
        channel = await connection.channel(publisher_confirms=True)
        # Declared with the consumer's own arguments, so a replay can run before the consumer.
        await declare_queue(channel, queue, [])
        dlq = await channel.get_queue(f"{queue}.dlq")
        exchange = await channel.get_exchange(EXCHANGE)
        count = 0
        while (message := await dlq.get(fail=False)) is not None:
            await exchange.publish(
                aio_pika.Message(
                    message.body,
                    message_id=message.message_id,
                    delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                    content_type=message.content_type,
                ),
                original_key(message, queue),
            )
            await message.ack()
            count += 1
        return count


if __name__ == "__main__":
    print(asyncio.run(replay(settings.rabbitmq_url, sys.argv[1])))
