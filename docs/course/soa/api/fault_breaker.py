"""M8: what ServiceClient (libs/wattprint_common/http.py) does while a callee hangs.

Runs inside the copilot container, driven by fault_breaker.sh, which pauses and unpauses the
callee when this script prints PAUSE_NOW / UNPAUSE_NOW and waits for /tmp/go1 and /tmp/go2.
Usage: python fault_breaker.py <name> <base_url> <path>
Rows: phase | call # | result (status or error code) | ms.
"""

import asyncio
import os
import sys
import time

from wattprint_common.http import ServiceClient

NAME, BASE, PATH = sys.argv[1:4]
OPEN_S = 10.0


async def call(c, n, phase):
    t = time.monotonic()
    try:
        r = await c.request("GET", PATH)
        res = str(r.status_code)
    except Exception as e:  # AppError: status_code and code say what the caller would return
        res = f"{getattr(e, 'status_code', type(e).__name__)} {getattr(e, 'code', '')}".strip()
    print(f"ROW {phase} | {n} | {res} | {(time.monotonic() - t) * 1000:.0f}", flush=True)


async def wait_for(path):
    while not os.path.exists(path):
        await asyncio.sleep(0.2)


async def main():
    for f in ("/tmp/go1", "/tmp/go2"):
        if os.path.exists(f):
            os.remove(f)
    on = ServiceClient(NAME, BASE, breaker_open_s=OPEN_S)  # defaults of the repo: 5 failures, 2 s, 2 retries
    for i in range(1, 6):
        await call(on, i, "before")
    print("PAUSE_NOW", flush=True)
    await wait_for("/tmp/go1")
    for i in range(1, 6):  # calls 1 and 2 reach the callee; the breaker opens on the 5th failed attempt
        await call(on, i, "during, breaker on")
    print(f"-- wait {OPEN_S:.0f} s: the breaker lets one trial call through (half-open)", flush=True)
    await asyncio.sleep(OPEN_S + 0.5)
    await call(on, 6, "during, half-open trial")  # callee still hung: the trial fails, breaker opens again
    await call(on, 7, "during, reopened")
    off = ServiceClient(NAME, BASE, breaker_failures=10**9)  # breaker never opens; timeouts and retries stay
    for i in range(1, 4):
        await call(off, i, "during, breaker off")
    bulk = ServiceClient(NAME, BASE, retries=0, breaker_failures=10**9, max_concurrent=4)
    print("-- bulkhead: 10 concurrent calls, max_concurrent=4, retries=0, breaker off", flush=True)
    await asyncio.gather(*(call(bulk, i, "during, bulkhead") for i in range(1, 11)))
    print("UNPAUSE_NOW", flush=True)
    await wait_for("/tmp/go2")
    t0 = time.monotonic()
    for i in range(1, 40):
        await call(on, i, "after, breaker on")
        if on._open_until == 0.0:
            print(f"-- breaker closed {time.monotonic() - t0:.1f} s after unpause", flush=True)
            break
        await asyncio.sleep(1)
    for i in range(1, 4):
        await call(on, i, "after, closed")
    for c in (on, off, bulk):
        await c.aclose()


asyncio.run(main())
