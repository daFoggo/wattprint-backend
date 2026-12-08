"""tool_client.call turns an unusual energy answer into a tool error, never an exception."""

import uuid

import httpx
import pytest

from copilot_service.services import tool_client
from copilot_service.services.toolkit import Ctx

OK = {"ok": True, "ms": 1, "data": {}, "detail": "x", "tier": "measured", "sources": [],
      "widgets": [], "links": [], "sql": None}  # fmt: skip


def ctx():
    return Ctx(None, uuid.uuid4(), None, "vi")


@pytest.mark.parametrize(
    ("name", "response", "error"),
    [
        ("create_watch", httpx.Response(409, json={}), tool_client.BUSY),
        ("weather", httpx.Response(200, json=OK | {"widgets": [{"kind": "nope"}]}),
         tool_client.UNAVAILABLE),
        ("weather", httpx.Response(200, json={"ok": True}), tool_client.UNAVAILABLE),
        ("weather", httpx.Response(404, json={}), "invalid call: energy answered 404"),
    ],
)  # fmt: skip
async def test_an_odd_answer_is_a_tool_error(monkeypatch, name, response, error):
    monkeypatch.setattr(tool_client, "_transport", httpx.MockTransport(lambda r: response))
    tool_client.reset()
    out, ok, _ = await tool_client.call(ctx(), name, {}, key="r:1:0")
    assert not ok and out.data == {"error": error}


async def test_writes_wait_for_the_slow_custom_watch(monkeypatch):
    seen = []

    async def spy(*a, **kw):
        seen.append(kw.get("total_s"))
        return httpx.Response(200, json=OK)

    monkeypatch.setattr(tool_client.energy(), "request", spy)
    await tool_client.call(ctx(), "create_watch", {}, key="r:1:0")
    await tool_client.call(ctx(), "weather", {})
    assert seen == [tool_client.WRITE_TOTAL_S, None]


async def test_a_failed_keyed_write_is_sent_once(monkeypatch):
    # a write waits up to WRITE_TOTAL_S; a second try would pass Envoy's 150 s idle limit
    sent = []

    def fail(request):
        sent.append(request)
        return httpx.Response(503, json={})

    monkeypatch.setattr(tool_client, "_transport", httpx.MockTransport(fail))
    tool_client.reset()
    await tool_client.call(ctx(), "create_watch", {}, key="r:1:0")
    assert len(sent) == 1
