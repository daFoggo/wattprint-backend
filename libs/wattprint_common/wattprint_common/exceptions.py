import socket
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import DBAPIError, InterfaceError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    code: str = "internal_error"
    message: str = "Internal server error"

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        headers: dict[str, str] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        self.message = message or self.message
        self.code = code or self.code
        self.headers = headers
        self.extra = extra or {}
        super().__init__(self.message)


class BadRequestError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "bad_request"
    message = "Bad request"


class UnauthorizedError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "unauthorized"
    message = "Could not validate credentials"


class ForbiddenError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "forbidden"
    message = "Forbidden"


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"
    message = "Resource not found"


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    code = "conflict"
    message = "Resource conflict"


class UnprocessableError(AppError):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    code = "unprocessable"
    message = "Unprocessable entity"


class ServiceUnavailableError(AppError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    code = "service_unavailable"
    message = "Service unavailable"


class ErrorBody(BaseModel):
    detail: str
    code: str


class ValidationBody(BaseModel):
    """FastAPI's own 422, which a route's declared 422 would otherwise replace in the schema."""

    detail: list[dict[str, Any]]
    code: str = "validation_error"


def codes(*maps: dict[int, str]) -> dict[int, str]:
    """Merge {status: "code, code"} maps; codes sharing a status are listed together."""
    out: dict[int, str] = {}
    for m in maps:
        for status_code, names in m.items():
            out[status_code] = f"{out[status_code]}, {names}" if status_code in out else names
    return out


def upstream(*names: str) -> dict[int, str]:
    """What a route answers when a service it calls is down (503) or slow (504); the codes are the
    ones `ServiceClient` raises for each callee (D7)."""
    return {
        503: ", ".join(f"{n}_unavailable" for n in names),
        504: ", ".join(f"{n}_timeout" for n in names),
    }


def errors(*maps: dict[int, str]) -> dict[int | str, dict[str, Any]]:
    """A route's `responses=`: each 4xx it answers, with the `code` values of the body."""
    return {
        s: {"model": ErrorBody | ValidationBody if s == 422 else ErrorBody, "description": d}
        for s, d in codes(*maps).items()
    }


async def app_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    body: dict[str, Any] = {"detail": exc.message, "code": exc.code, **exc.extra}
    return JSONResponse(body, status_code=exc.status_code, headers=exc.headers)


async def not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    """A 404 (unknown path or raised HTTPException) gets a `code`; others stay as they were."""
    assert isinstance(exc, StarletteHTTPException)
    if exc.status_code != status.HTTP_404_NOT_FOUND:
        return await http_exception_handler(request, exc)
    body = {"detail": exc.detail, "code": "not_found"}
    return JSONResponse(body, status_code=exc.status_code, headers=getattr(exc, "headers", None))


async def validation_handler(_: Request, exc: Exception) -> JSONResponse:
    """FastAPI's own 422: `detail` stays the list of problems, `code` is added."""
    assert isinstance(exc, RequestValidationError)
    body = {"detail": jsonable_encoder(exc.errors()), "code": "validation_error"}
    return JSONResponse(body, status_code=status.HTTP_422_UNPROCESSABLE_CONTENT)


class DatabaseUnavailableError(ServiceUnavailableError):
    code = "database_unavailable"
    message = "Database unavailable"


_DB_DOWN_RETRY_AFTER = "5"


async def db_unavailable_handler(request: Request, exc: Exception) -> JSONResponse:
    # DBAPIError covers OperationalError/InterfaceError; only a lost connection counts, not bad SQL.
    # The raw OSError/TimeoutError cases are what a refused or unresolvable host raises at connect.
    is_db_down = (
        isinstance(exc, OperationalError | InterfaceError | TimeoutError | ConnectionError)
        or isinstance(exc, socket.gaierror)
        or (isinstance(exc, DBAPIError) and exc.connection_invalidated)
    )
    if not is_db_down:
        raise exc
    err = DatabaseUnavailableError(headers={"Retry-After": _DB_DOWN_RETRY_AFTER})
    return await app_error_handler(request, err)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(StarletteHTTPException, not_found_handler)
    app.add_exception_handler(RequestValidationError, validation_handler)
    for exc_type in (DBAPIError, TimeoutError, OSError):
        app.add_exception_handler(exc_type, db_unavailable_handler)
