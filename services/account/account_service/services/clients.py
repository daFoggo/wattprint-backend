"""The service account calls: notification, for the merged outbound log and erasure."""

import httpx
from wattprint_common.exceptions import ServiceUnavailableError
from wattprint_common.http import GatewayTimeoutError, ServiceClient

from account_service.settings import settings

# A callee that is down, slow or refusing: the caller answers with what it has.
UNAVAILABLE = (ServiceUnavailableError, GatewayTimeoutError, httpx.HTTPStatusError)

_made: dict[str, ServiceClient] = {}
_transport = None  # tests put a MockTransport here (and empty _made)


def notification() -> ServiceClient:
    if "notification" not in _made:
        _made["notification"] = ServiceClient(
            "notification",
            settings.notification_url,
            headers={"X-Service-Key": settings.internal_service_key},
            retries=1,
            transport=_transport,
        )
    return _made["notification"]


_energy_transport = None  # tests put an ASGITransport here (and empty _made)


def energy() -> ServiceClient:
    """The home profile service: core itself until energy is split out (M4)."""
    if "energy" not in _made:
        _made["energy"] = ServiceClient(
            "energy",
            settings.energy_url,
            headers={"X-Service-Key": settings.internal_service_key},
            transport=_energy_transport,
        )
    return _made["energy"]


_copilot_transport = None  # tests put a MockTransport here (and empty _made)


def copilot() -> ServiceClient:
    """The copilot service: core itself until copilot is split out (M6)."""
    if "copilot" not in _made:
        _made["copilot"] = ServiceClient(
            "copilot",
            settings.copilot_url,
            headers={"X-Service-Key": settings.internal_service_key},
            transport=_copilot_transport,
        )
    return _made["copilot"]
