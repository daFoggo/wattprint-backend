"""Who is calling, as the gateway's ext_authz decided (target.md, section 6).

The headers are trusted only when settings.trust_gateway_headers is on and the request carries
settings.gateway_key, which Envoy overwrites on every upstream request. A value of "none" is empty.
"""

import hmac
import uuid
from dataclasses import dataclass

from fastapi import Depends, Request

from . import runtime
from .exceptions import ForbiddenError

NONE = "none"


@dataclass(frozen=True)
class GatewayIdentity:
    account_id: uuid.UUID
    home_id: uuid.UUID | None
    role: str | None
    detail: str | None
    demo: bool
    owner: bool
    consents: frozenset[str]
    roles: tuple[str, ...]


def _opt(value: str | None) -> str | None:
    return None if value in (None, "", NONE) else value


def from_gateway(request: Request) -> bool:
    """Whether the headers the gateway sets can be trusted on this request."""
    if not (runtime.settings.trust_gateway_headers and runtime.settings.gateway_key):
        return False
    sent = request.headers.get("x-gateway-key", "")
    return hmac.compare_digest(sent.encode(), runtime.settings.gateway_key.encode())


def gateway_identity(request: Request) -> GatewayIdentity | None:
    """The caller the gateway named, or None when the request did not come through it."""
    if not from_gateway(request):
        return None
    h = request.headers
    try:
        account = uuid.UUID(h.get("x-account-id", ""))
        home = _opt(h.get("x-home-id"))
        return GatewayIdentity(
            account_id=account,
            home_id=uuid.UUID(home) if home else None,
            role=_opt(h.get("x-home-role")),
            detail=_opt(h.get("x-home-detail")),
            demo=h.get("x-home-demo") == "true",
            owner=h.get("x-home-owner") == "true",
            consents=frozenset((_opt(h.get("x-consents")) or "").split(",")) - {""},
            roles=tuple(r for r in (_opt(h.get("x-user-roles")) or "").split(",") if r),
        )
    except ValueError:
        return None  # a malformed id from a request that has the key: fall back to the JWT path


class ServiceKeyError(ForbiddenError):
    code = "service_key_invalid"
    message = "Internal route"


def _service_key(request: Request) -> None:
    key = request.headers.get("x-service-key", "")
    if not runtime.settings.internal_service_key or not hmac.compare_digest(
        key.encode(), runtime.settings.internal_service_key.encode()
    ):
        raise ServiceKeyError


# Guards every /internal route (Envoy 404s the prefix; this is the second lock).
require_service_key = Depends(_service_key)
