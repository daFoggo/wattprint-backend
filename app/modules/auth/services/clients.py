"""The service account calls: notification, for the merged outbound log (target.md, section 4)."""

import httpx

from app.common.exceptions import ServiceUnavailableError
from app.common.http import GatewayTimeoutError, ServiceClient
from app.config import settings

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
