import importlib.util
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import func, select

from copilot_service.database import SessionLocal
from copilot_service.models import Conversation, Message

# Not `from scripts import ...`: core has a `scripts` package too and both are on the test path.
spec = importlib.util.spec_from_file_location(
    "seed_chat_demo", Path(__file__).parents[1] / "scripts" / "seed_chat_demo.py"
)
seed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seed)

NOW = datetime(2026, 12, 9, 12, tzinfo=UTC)


def test_build_is_deterministic_and_has_200_plus_messages():
    home, user = uuid.uuid4(), uuid.uuid4()
    convs, msgs = seed.build(home, user, 12, 10, NOW)
    assert (convs, msgs) == seed.build(home, user, 12, 10, NOW)
    assert len(msgs) == 240 and len({m["id"] for m in msgs}) == 240
    assert all(c["title"].startswith("[sim] ") for c in convs)


async def test_seed_twice_does_not_double_and_purge_removes():
    home, user = uuid.uuid4(), uuid.uuid4()
    count = (
        select(func.count(Message.id))
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(Conversation.home_id == home)
    )
    async with SessionLocal() as s, s.begin():
        assert await seed.seed(s, home, user, now=NOW) == 240
    async with SessionLocal() as s, s.begin():
        assert await seed.seed(s, home, user, now=NOW) == 0
        assert await s.scalar(count) == 240
    async with SessionLocal() as s, s.begin():
        assert await seed.purge(s, home, user) == 12
        assert await s.scalar(count) == 0
