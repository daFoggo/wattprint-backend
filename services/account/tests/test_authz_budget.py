import asyncio
import uuid
from types import SimpleNamespace

import httpx
from wattprint_common.http import ServiceClient

from account_service.routes import internal
from account_service.services import clients


async def test_copilot_authz_answers_daily_in_time_and_the_breaker_hears_of_it(monkeypatch):
    async def hung(_):
        await asyncio.sleep(10)

    core = ServiceClient("energy", "http://core", transport=httpx.MockTransport(hung))
    monkeypatch.setattr(clients, "energy", lambda: core)
    member = SimpleNamespace(home_id=uuid.uuid4(), role="owner", detail="full")
    # envoy.yaml gives ext_authz 2s; past it the caller gets 503 instead of the lowest level
    got = await asyncio.wait_for(internal._detail(member, "api/v1/copilot/chat"), 1.5)
    assert got == "daily"
    assert core._failures >= 1  # or a slow core is waited on by every request, for ever
    await core.aclose()
