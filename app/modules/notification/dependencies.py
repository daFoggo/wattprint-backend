import hmac
import uuid
from typing import Annotated

from fastapi import Depends, Header, Request

from app.common.exceptions import ForbiddenError, UnauthorizedError
from app.common.identity import gateway_identity
from app.config import settings


class InvalidCredentialsError(UnauthorizedError):
    code = "invalid_credentials"
    message = "Could not validate credentials"

    def __init__(self) -> None:
        super().__init__(headers={"WWW-Authenticate": "Bearer"})


def caller(request: Request) -> uuid.UUID:
    """The account the gateway named. This service never validates a JWT and never reads users."""
    identity = gateway_identity(request)
    if identity is None:
        raise InvalidCredentialsError
    return identity.account_id


CallerId = Annotated[uuid.UUID, Depends(caller)]


class ServiceKeyError(ForbiddenError):
    code = "service_key_invalid"
    message = "Internal route"


def service_key(x_service_key: Annotated[str, Header()] = "") -> None:
    if not settings.internal_service_key or not hmac.compare_digest(
        x_service_key.encode(), settings.internal_service_key.encode()
    ):
        raise ServiceKeyError


ServiceCaller = Depends(service_key)
