import uuid
from typing import Annotated

from fastapi import Depends, Request
from wattprint_common.exceptions import UnauthorizedError
from wattprint_common.identity import gateway_identity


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

# What CallerId answers, for the routes' `responses=`.
CALLER_ERRORS = {401: "invalid_credentials"}
