"""What core asks the account service about other members (target.md, section 4).

Cached 30 s. Fails closed: when the answer is missing or the call fails, a member sees days only
and nobody is an owner.
"""

import time
import uuid

from wattprint_common.exceptions import AppError
from wattprint_common.http import ServiceClient

from app.config import settings

TTL_S = 30.0
transport = None  # tests put an ASGITransport (or MockTransport) here, then call reset()
_client: ServiceClient | None = None
_cache: dict[tuple, tuple[float, object]] = {}


def reset() -> None:
    global _client
    _client = None
    _cache.clear()


def _account() -> ServiceClient:
    global _client
    if _client is None:
        _client = ServiceClient(
            "account",
            settings.account_url,
            headers={"X-Service-Key": settings.internal_service_key},
            transport=transport,
        )
    return _client


async def _get(key: tuple, path: str, params: dict | None, read, closed):
    hit = _cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    try:
        r = await _account().request("GET", path, params=params)
    except AppError:
        return closed
    if r.status_code != 200:
        return closed
    value = read(r.json())
    _cache[key] = (time.monotonic() + TTL_S, value)
    return value


async def detail(home_id: uuid.UUID, user_id: uuid.UUID) -> str:
    """The member's level in the home: 'daily' unless the account service says otherwise."""
    return await _get(
        ("detail", home_id, user_id),
        f"/internal/users/{user_id}/membership",
        {"home_id": str(home_id)},
        lambda body: body["detail"],
        "daily",
    )


async def owners(home_id: uuid.UUID) -> list[uuid.UUID]:
    """The ids of the home's owners (a recipients listing filtered by role); none on failure."""
    return await _get(
        ("owners", home_id),
        f"/internal/homes/{home_id}/recipients",
        None,
        lambda body: [
            uuid.UUID(str(m["user_id"])) for m in body["members"] if m["role"] == "owner"
        ],
        [],
    )
