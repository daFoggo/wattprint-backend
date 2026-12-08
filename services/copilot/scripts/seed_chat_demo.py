"""Simulated Wappi chat history for one home and user, so the chat list has 200+ messages (Web D15).

SIMULATED DATA: every conversation title starts with `[sim] `; ids are derived from (home, user,
index), so a re-run writes the same rows and `ON CONFLICT DO NOTHING` keeps the count. `--purge`
deletes the `[sim] ` conversations of that home and user (their messages go by cascade). Writes
copilot's own database only (the service's SessionLocal); no tool call or usage is faked.

    docker compose cp services/copilot/scripts/seed_chat_demo.py \
        copilot:/code/services/copilot/scripts/   # the image holds no bind mount
    docker compose exec -T copilot python -m scripts.seed_chat_demo --home <uuid> --user <uuid>
    docker compose exec -T copilot python -m scripts.seed_chat_demo --purge [--home .. --user ..]

Without --home and --user it takes the home and user of the newest conversation already stored.
"""

import argparse
import asyncio
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert

from copilot_service.models import Conversation, Message

TAG = "[sim] "
TOPICS = (
    ("điện tiêu thụ hôm nay", "Hôm nay nhà bạn dùng {v:.1f} kWh, {d} so với hôm qua."),
    ("tiền điện tháng này", "Tạm tính tiền điện tháng này khoảng {v:.0f} nghìn đồng."),
    ("thiết bị tốn điện nhất", "Thiết bị chiếm nhiều điện nhất tuần qua dùng {v:.1f} kWh."),
    ("điện chờ ban đêm", "Ban đêm nhà bạn chờ khoảng {v:.0f} W, nên kiểm tra thiết bị đang cắm."),
    ("bậc giá điện", "Bạn còn {v:.0f} kWh nữa là sang bậc giá kế tiếp."),
    ("mẹo tiết kiệm", "Giảm {v:.1f} độ nhiệt đặt có thể bớt vài phần trăm điện mỗi tháng."),
)


def build(home: uuid.UUID, user: uuid.UUID, conversations: int, pairs: int, now: datetime):
    """(conversation rows, message rows): `pairs` question/answer pairs in each conversation."""
    ns = uuid.uuid5(home, f"sim:{user}")
    convs, msgs = [], []
    for c in range(conversations):
        cid = uuid.uuid5(ns, f"conv:{c}")
        start = now - timedelta(days=c, minutes=pairs * 2)
        topic, template = TOPICS[c % len(TOPICS)]
        for p in range(pairs):
            v = 3 + (c * 7 + p * 3) % 40
            at = start + timedelta(minutes=2 * p)
            q = f"Cho mình hỏi về {topic}, lần {p + 1}?"
            a = template.format(v=v, d="cao hơn" if p % 2 else "thấp hơn")
            msgs.append(
                {"id": uuid.uuid5(cid, f"q:{p}"), "conversation_id": cid, "role": "user"}
                | {"content": q, "created_at": at}
            )
            msgs.append(
                {"id": uuid.uuid5(cid, f"a:{p}"), "conversation_id": cid, "role": "assistant"}
                | {"content": a, "created_at": at + timedelta(seconds=20)}
            )
        convs.append(
            {
                "id": cid,
                "home_id": home,
                "user_id": user,
                "title": f"{TAG}{topic.capitalize()} ({c + 1})",
                "created_at": start,
                "updated_at": start + timedelta(minutes=2 * pairs),
            }
        )
    return convs, msgs


async def seed(s, home, user, conversations=12, pairs=10, now=None) -> int:
    """Insert the missing rows; returns how many messages were added."""
    convs, msgs = build(home, user, conversations, pairs, now or datetime.now(UTC))
    await s.execute(insert(Conversation).values(convs).on_conflict_do_nothing())
    done = await s.execute(insert(Message).values(msgs).on_conflict_do_nothing())
    return done.rowcount


async def purge(s, home, user) -> int:
    done = await s.execute(
        delete(Conversation).where(
            Conversation.home_id == home,
            Conversation.user_id == user,
            Conversation.title.like(f"{TAG}%"),
        )
    )
    return done.rowcount


async def main(home: str | None, user: str | None, do_purge: bool, conversations: int) -> None:
    from copilot_service.database import SessionLocal

    async with SessionLocal() as s, s.begin():
        if home and user:
            h, u = uuid.UUID(home), uuid.UUID(user)
        else:
            row = (
                await s.execute(
                    select(Conversation.home_id, Conversation.user_id)
                    .order_by(Conversation.updated_at.desc())
                    .limit(1)
                )
            ).first()
            if row is None:
                raise SystemExit("no conversation stored yet: pass --home and --user")
            h, u = row
        if do_purge:
            print(f"purged {await purge(s, h, u)} simulated conversation(s) of {h}")
            return
        added = await seed(s, h, u, conversations)
        total = await s.scalar(
            select(func.count(Message.id))
            .join(Conversation, Conversation.id == Message.conversation_id)
            .where(
                Conversation.home_id == h,
                Conversation.user_id == u,
                Conversation.title.like(f"{TAG}%"),
            )
        )
        print(f"added {added} message(s); {total} simulated message(s) for home {h}, user {u}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--home")
    ap.add_argument("--user")
    ap.add_argument("--conversations", type=int, default=12, help="10 question/answer pairs each")
    ap.add_argument("--purge", action="store_true", help="delete the simulated conversations")
    a = ap.parse_args()
    asyncio.run(main(a.home, a.user, a.purge, a.conversations))
