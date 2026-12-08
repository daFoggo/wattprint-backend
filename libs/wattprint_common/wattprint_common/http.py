"""The one way a service calls another (docs/system/architecture/target.md, section 4).

Timeouts, bounded retries, 503/504 for a callee that is down or slow, 4xx passed on as the callee
sent it, a breaker and a bulkhead per callee, X-Request-Id and Idempotency-Key forwarded.
"""

import asyncio
import time

import httpx

from .exceptions import AppError, ServiceUnavailableError
from .request_id import request_id


class GatewayTimeoutError(AppError):
    status_code = 504
    code = "service_timeout"
    message = "A service did not answer in time"


def _unavailable(name: str, message: str, retry_after: float = 5) -> ServiceUnavailableError:
    return ServiceUnavailableError(
        message,
        code=f"{name}_unavailable",
        headers={"Retry-After": str(max(1, round(retry_after)))},
    )


class ServiceClient:
    """One callee. Retries only what is safe to repeat: a GET, or a write carrying an
    Idempotency-Key. The breaker opens after `breaker_failures` failures in a row (a refused
    connection, a timeout or a 5xx) and answers 503 at once for `breaker_open_s`, then lets one
    call through. The bulkhead refuses (503) when `max_concurrent` calls are already in flight."""

    def __init__(
        self,
        name: str,
        base_url: str,
        *,
        connect_s: float = 0.5,
        total_s: float = 2.0,
        retries: int = 2,
        backoff_s: float = 0.2,
        breaker_failures: int = 5,
        breaker_open_s: float = 30.0,
        max_concurrent: int = 32,
        transport: httpx.AsyncBaseTransport | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.name, self.retries, self.backoff_s = name, retries, backoff_s
        self.total_s, self.connect_s = total_s, connect_s
        self.breaker_failures, self.breaker_open_s = breaker_failures, breaker_open_s
        self._failures, self._open_until, self._trial = 0, 0.0, False
        self._slots = asyncio.Semaphore(max_concurrent)
        self._client = httpx.AsyncClient(base_url=base_url, transport=transport, headers=headers)

    async def aclose(self) -> None:
        await self._client.aclose()

    def _check_breaker(self) -> bool:
        """Raises while open; True when this call is the half-open trial."""
        left = self._open_until - time.monotonic()
        if left > 0:
            raise _unavailable(self.name, f"{self.name} is failing; not calling it", left)
        if self._trial:  # one call is testing the callee, the rest wait
            raise _unavailable(self.name, f"{self.name} is being tested", 1)
        if self._open_until:  # the pause is over: this call is the trial
            self._trial, self._failures = True, self.breaker_failures - 1
            return True
        return False

    def _failed(self) -> None:
        self._trial = False
        self._failures += 1
        if self._failures >= self.breaker_failures:
            self._open_until = time.monotonic() + self.breaker_open_s

    async def request(
        self,
        method: str,
        path: str,
        *,
        json=None,
        params=None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
        total_s: float | None = None,
    ) -> httpx.Response:
        trial = self._check_breaker()
        try:
            return await self._send(method, path, json, params, headers, idempotency_key, total_s)
        finally:
            if trial:  # however the trial ended, the next call may try
                self._trial = False

    async def _send(self, method, path, json, params, headers, idempotency_key, total_s):
        if self._slots.locked():
            raise _unavailable(self.name, f"{self.name} has too many calls in flight")
        sent = {**(headers or {}), "X-Request-Id": request_id.get()}
        if idempotency_key:
            sent["Idempotency-Key"] = idempotency_key
        repeatable = method.upper() == "GET" or bool(idempotency_key)
        attempts = 1 + (self.retries if repeatable else 0)
        total = total_s or self.total_s
        timeout = httpx.Timeout(total, connect=self.connect_s)
        async with self._slots:
            for attempt in range(attempts):
                last = attempt == attempts - 1
                try:  # an open breaker (a failed trial included) ends the retries too
                    async with asyncio.timeout(total):  # httpx times each read, not the whole call
                        r = await self._client.request(
                            method, path, json=json, params=params, headers=sent, timeout=timeout
                        )
                except httpx.TimeoutException, TimeoutError:
                    self._failed()
                    if last or self._open_until > time.monotonic():
                        raise GatewayTimeoutError(
                            f"{self.name} did not answer in time", code=f"{self.name}_timeout"
                        ) from None
                except httpx.TransportError:
                    self._failed()
                    if last or self._open_until > time.monotonic():
                        raise _unavailable(self.name, f"{self.name} is unreachable") from None
                else:
                    if r.status_code < 500:
                        self._failures, self._open_until, self._trial = 0, 0.0, False
                        return r  # a 4xx is the callee's answer, not a failure
                    self._failed()
                    if last or self._open_until > time.monotonic():
                        raise _unavailable(self.name, f"{self.name} failed ({r.status_code})")
                await asyncio.sleep(self.backoff_s * 2**attempt)
        raise AssertionError("unreachable")  # pragma: no cover
