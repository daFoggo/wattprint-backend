from wattprint_common.exceptions import (
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    UnprocessableError,
)


class NotAuthenticatedError(UnauthorizedError):
    code = "invalid_credentials"
    message = "Could not validate credentials"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message, headers={"WWW-Authenticate": "Bearer"})


class HomeNotFoundError(NotFoundError):
    code = "home_not_found"
    message = "This account is not a member of any home"


class HomeOwnerRequiredError(ForbiddenError):
    code = "home_owner_required"
    message = "Only the home's owner can change it"


class DemoHomeReadOnlyError(ForbiddenError):
    code = "demo_home_read_only"
    message = "A demo home's data is public and cannot be erased"


class HomeReadOnlyError(ForbiddenError):
    code = "home_read_only"
    message = "This demo home is read-only"


class DetailRestrictedError(ForbiddenError):
    code = "detail_restricted"
    message = "The home's owner lets you see days only"


class UnknownProvinceError(UnprocessableError):
    code = "unknown_province"
    message = "No such province"
