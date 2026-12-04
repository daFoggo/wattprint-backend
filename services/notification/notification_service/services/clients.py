"""The two services this one calls: account and energy (docs/system/architecture/target.md,
section 4)."""

import uuid

from wattprint_common.exceptions import ServiceUnavailableError
from wattprint_common.http import GatewayTimeoutError, ServiceClient

from notification_service.settings import settings

# A callee that is down or slow: the caller reschedules and does not count an attempt.
UNAVAILABLE = (ServiceUnavailableError, GatewayTimeoutError)

_made: dict[str, ServiceClient] = {}
_transport = None  # tests put a MockTransport here (and empty _made)


def _client(name: str, url: str) -> ServiceClient:
    if name not in _made:
        key = {"X-Service-Key": settings.internal_service_key}
        _made[name] = ServiceClient(name, url, headers=key, transport=_transport)
    return _made[name]


def account() -> ServiceClient:
    return _client("account", settings.account_url)


def energy() -> ServiceClient:
    return _client("energy", settings.energy_url)


async def recipient(user_id: uuid.UUID) -> dict | None:
    """The account's current answer for one user (email, consent, role), None when unknown."""
    r = await account().request("GET", f"/internal/users/{user_id}/recipient")
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r.json()
