import json

import pytest

from scripts import demo_dlq


def test_poison_message_cannot_be_parsed_and_is_labelled():
    m = demo_dlq.poison_message("x")
    assert m.message_id == "demo-dlq-x"
    assert m.delivery_mode.name == "PERSISTENT"
    with pytest.raises(ValueError):
        json.loads(m.body)


def test_delivered_reads_the_management_counter():
    assert demo_dlq.delivered({"message_stats": {"deliver": 6}}) == 6
    assert demo_dlq.delivered({}) == 0


async def test_demo_key_is_bound_and_replay_uses_it(monkeypatch):
    from app.consumers import KEYS
    from scripts.replay_dlq import original_key

    calls = []

    async def fake_declare(ch, name, keys):
        calls.append((name, list(keys)))

    monkeypatch.setattr(demo_dlq, "declare_queue", fake_declare)
    await demo_dlq.bind_demo_key(None, "q")
    assert calls == [("q", [demo_dlq.DEMO_KEY])]
    assert demo_dlq.DEMO_KEY not in KEYS  # no real publisher routes it

    class Dead:
        headers = {"x-death": [{"routing-keys": [demo_dlq.DEMO_KEY]}]}

    assert original_key(Dead(), "q") == demo_dlq.DEMO_KEY


def test_depth_reads_waiting_messages():
    assert demo_dlq.depth({"messages": 3}) == 3
    assert demo_dlq.depth({}) == 0
