import httpx
import pytest
from wattprint_common.exceptions import ServiceUnavailableError
from wattprint_common.http import GatewayTimeoutError, ServiceClient


def client(handler, **kw):
    kw.setdefault("backoff_s", 0)
    return ServiceClient("energy", "http://energy", transport=httpx.MockTransport(handler), **kw)


async def test_a_4xx_is_the_callee_s_answer_and_is_not_retried():
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(404, json={"code": "home_not_found"})

    r = await client(handler).request("GET", "/x")
    assert r.status_code == 404 and len(calls) == 1


async def test_a_get_is_retried_twice_then_503():
    calls = []

    def handler(req):
        calls.append(req)
        raise httpx.ConnectError("refused")

    with pytest.raises(ServiceUnavailableError) as e:
        await client(handler).request("GET", "/x")
    assert len(calls) == 3
    assert e.value.code == "energy_unavailable" and "Retry-After" in e.value.headers


async def test_a_timeout_is_504_and_names_the_callee():
    def handler(req):
        raise httpx.ReadTimeout("slow")

    with pytest.raises(GatewayTimeoutError) as e:
        await client(handler).request("GET", "/x")
    assert (e.value.status_code, e.value.code) == (504, "energy_timeout")


async def test_a_post_is_retried_only_with_an_idempotency_key():
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(200) if len(calls) == 3 else httpx.Response(502)

    with pytest.raises(ServiceUnavailableError):
        await client(handler).request("POST", "/x", json={})
    assert len(calls) == 1
    calls.clear()
    r = await client(handler).request("POST", "/x", json={}, idempotency_key="k1")
    assert r.status_code == 200 and len(calls) == 3
    assert calls[-1].headers["idempotency-key"] == "k1"


async def test_the_request_id_is_forwarded():
    from wattprint_common.request_id import request_id

    seen = []
    token = request_id.set("rid-7")
    try:
        await client(lambda req: seen.append(req) or httpx.Response(200)).request("GET", "/x")
    finally:
        request_id.reset(token)
    assert seen[0].headers["x-request-id"] == "rid-7"


async def test_the_breaker_opens_after_five_failures_and_tries_again_after_the_pause(monkeypatch):
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(500)

    c = client(handler, retries=0, breaker_open_s=30)
    for _ in range(5):
        with pytest.raises(ServiceUnavailableError):
            await c.request("GET", "/x")
    assert len(calls) == 5
    with pytest.raises(ServiceUnavailableError):  # open: not even sent
        await c.request("GET", "/x")
    assert len(calls) == 5
    c._open_until -= 31  # the pause is over
    with pytest.raises(ServiceUnavailableError):  # one trial, which fails and re-opens
        await c.request("GET", "/x")
    assert len(calls) == 6
    with pytest.raises(ServiceUnavailableError):
        await c.request("GET", "/x")
    assert len(calls) == 6


async def test_a_full_bulkhead_refuses_at_once():
    import asyncio

    gate = asyncio.Event()

    async def handler(req):
        await gate.wait()
        return httpx.Response(200)

    c = client(handler, max_concurrent=1)
    first = asyncio.create_task(c.request("GET", "/x"))
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    with pytest.raises(ServiceUnavailableError):
        await c.request("GET", "/x")
    gate.set()
    assert (await first).status_code == 200


async def test_a_success_resets_the_failure_count():
    outcomes = iter([500, 500, 500, 500, 200, 500, 500, 500, 500])
    c = client(lambda req: httpx.Response(next(outcomes)), retries=0)
    for _ in range(4):
        with pytest.raises(ServiceUnavailableError):
            await c.request("GET", "/x")
    assert (await c.request("GET", "/x")).status_code == 200
    for _ in range(4):  # four more: still closed, because the success reset the count
        with pytest.raises(ServiceUnavailableError) as e:
            await c.request("GET", "/x")
        assert "failing" not in e.value.message


async def test_total_time_is_a_real_cap_and_half_open_lets_one_call_through():
    import asyncio

    async def slow(req):
        await asyncio.sleep(1)
        return httpx.Response(200)

    with pytest.raises(GatewayTimeoutError):
        await client(slow, total_s=0.05, retries=0).request("GET", "/x")

    calls = []

    async def hang(req):
        calls.append(req)
        await asyncio.sleep(0.2)
        return httpx.Response(500)

    c = client(hang, retries=0, breaker_failures=1, breaker_open_s=30)
    with pytest.raises(ServiceUnavailableError):
        await c.request("GET", "/x")
    c._open_until -= 31
    trial = asyncio.create_task(c.request("GET", "/x"))
    await asyncio.sleep(0.05)
    with pytest.raises(ServiceUnavailableError) as e:  # a second call while the trial runs
        await c.request("GET", "/x")
    assert "tested" in e.value.message and len(calls) == 2
    with pytest.raises(ServiceUnavailableError):
        await trial


async def test_a_failed_trial_reopens_the_breaker_and_stops_the_retries():
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(500)

    c = client(handler, retries=2, breaker_failures=1, breaker_open_s=30)
    with pytest.raises(ServiceUnavailableError):
        await c.request("GET", "/x")
    assert len(calls) == 1  # the first failure opened the breaker: no retry
    c._open_until -= 31  # the pause is over: the next call is the trial
    with pytest.raises(ServiceUnavailableError):
        await c.request("GET", "/x")
    assert len(calls) == 2


async def test_a_refused_trial_does_not_block_the_callee_for_good():
    import asyncio

    gate = asyncio.Event()

    async def handler(req):
        await gate.wait()
        return httpx.Response(200)

    c = client(handler, retries=0, breaker_failures=1, max_concurrent=1)
    c._failures, c._open_until = 1, 1.0  # open long ago: the next call is the trial
    busy = asyncio.create_task(c._send("GET", "/x", None, None, None, None, None))
    await asyncio.sleep(0)
    with pytest.raises(ServiceUnavailableError):  # the trial finds the bulkhead full
        await c.request("GET", "/x")
    assert c._trial is False
    gate.set()
    await busy
