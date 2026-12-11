"""Keycloak Admin API client for native account settings (`wattprint-account-admin`)."""

import logging
import time
from typing import Any

import httpx

from account_service.settings import settings

from ..utils.exceptions import AccountAdminUnavailableError, EmailTakenError

log = logging.getLogger(__name__)

ADMIN_CLIENT_ID = "wattprint-account-admin"
_SUPPORTED_LOCALES = frozenset({"vi", "en"})
_TOKEN_SAFETY_MARGIN_S = 30.0
_TIMEOUT_S = 10.0

_transport: httpx.AsyncBaseTransport | None = None  # tests put a MockTransport here
_cached_token: str | None = None
_token_expires_at: float = 0.0


class PasswordPolicyError(Exception):
    """Keycloak refused the new password against the realm password policy."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class UserValidationError(Exception):
    """Keycloak refused a profile field value (400, e.g. prohibited characters)."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


def _reset_token_cache() -> None:
    global _cached_token, _token_expires_at
    _cached_token = None
    _token_expires_at = 0.0


def _admin_base() -> str:
    return settings.token_url.split("/protocol/")[0].replace("/realms/", "/admin/realms/", 1)


async def _fetch_token(client: httpx.AsyncClient) -> str:
    global _cached_token, _token_expires_at
    secret = settings.account_admin_client_secret
    if not secret:
        raise AccountAdminUnavailableError()
    try:
        r = await client.post(
            settings.token_url,
            data={
                "grant_type": "client_credentials",
                "client_id": ADMIN_CLIENT_ID,
                "client_secret": secret,
            },
        )
    except httpx.HTTPError as e:
        log.warning("account admin: token request failed: %s", type(e).__name__)
        raise AccountAdminUnavailableError() from e
    if r.status_code != 200:
        log.warning("account admin: token refused (%s)", r.status_code)
        raise AccountAdminUnavailableError()
    data = r.json()
    token = data["access_token"]
    expires_in = float(data.get("expires_in", 60))
    _cached_token = token
    _token_expires_at = time.monotonic() + max(0.0, expires_in - _TOKEN_SAFETY_MARGIN_S)
    return token


async def _get_token(client: httpx.AsyncClient) -> str:
    if _cached_token and time.monotonic() < _token_expires_at:
        return _cached_token
    return await _fetch_token(client)


async def _request(
    method: str,
    path: str,
    *,
    params: dict[str, Any] | None = None,
    json_body: Any = None,
    ok_statuses: tuple[int, ...] = (200, 204),
    allow_400: bool = False,
    allow_409: bool = False,
) -> httpx.Response:
    if not settings.account_admin_client_secret:
        raise AccountAdminUnavailableError()
    url = f"{_admin_base()}{path}"
    async with httpx.AsyncClient(transport=_transport, timeout=_TIMEOUT_S) as client:
        for attempt in range(2):
            token = await _get_token(client)
            try:
                r = await client.request(
                    method,
                    url,
                    params=params,
                    json=json_body,
                    headers={"Authorization": f"Bearer {token}"},
                )
            except httpx.HTTPError as e:
                log.warning("account admin: %s %s failed: %s", method, path, type(e).__name__)
                raise AccountAdminUnavailableError() from e
            if r.status_code == 401 and attempt == 0:
                _reset_token_cache()
                continue
            if (
                r.status_code in ok_statuses
                or (allow_400 and r.status_code == 400)
                or (allow_409 and r.status_code == 409)
            ):
                return r
            log.warning("account admin: %s %s answered %s", method, path, r.status_code)
            raise AccountAdminUnavailableError()
    raise AccountAdminUnavailableError()


async def get_user(sub: str) -> dict[str, Any]:
    r = await _request("GET", f"/users/{sub}", ok_statuses=(200,))
    return r.json()


async def update_user(sub: str, changes: dict[str, Any], *, allow_400: bool = False) -> None:
    """GET full representation, merge changes, PUT back (Keycloak 24+ drops omitted attributes)."""
    rep = await get_user(sub)
    rep.update(changes)
    r = await _request(
        "PUT",
        f"/users/{sub}",
        json_body=rep,
        ok_statuses=(204,),
        allow_400=allow_400,
        allow_409=True,
    )
    if r.status_code == 400:
        try:
            body = r.json()
        except ValueError:
            body = {}
        message = body.get("errorMessage") if isinstance(body, dict) else None
        raise UserValidationError(message if isinstance(message, str) else "Invalid profile value")
    if r.status_code == 409:
        raise EmailTakenError


async def find_by_email(email: str) -> list[dict[str, Any]]:
    r = await _request(
        "GET",
        "/users",
        params={"email": email, "exact": "true"},
        ok_statuses=(200,),
    )
    return r.json()


async def credentials(sub: str) -> list[dict[str, Any]]:
    r = await _request("GET", f"/users/{sub}/credentials", ok_statuses=(200,))
    return r.json()


async def delete_credential(sub: str, credential_id: str) -> None:
    await _request(
        "DELETE",
        f"/users/{sub}/credentials/{credential_id}",
        ok_statuses=(204, 404),
    )


async def reset_password(sub: str, password: str) -> None:
    r = await _request(
        "PUT",
        f"/users/{sub}/reset-password",
        json_body={"type": "password", "value": password, "temporary": False},
        ok_statuses=(204,),
        allow_400=True,
    )
    if r.status_code == 400:
        try:
            body = r.json()
        except ValueError:
            body = {}
        msg = (
            body.get("error_description")
            or body.get("errorMessage")
            or body.get("error")
            or "Password does not meet the policy"
        )
        raise PasswordPolicyError(str(msg))


async def federated_identities(sub: str) -> list[dict[str, Any]]:
    r = await _request("GET", f"/users/{sub}/federated-identity", ok_statuses=(200,))
    return r.json()


async def unlink_identity(sub: str, provider: str) -> None:
    await _request(
        "DELETE",
        f"/users/{sub}/federated-identity/{provider}",
        ok_statuses=(204, 404),
    )


async def sessions(sub: str) -> list[dict[str, Any]]:
    r = await _request("GET", f"/users/{sub}/sessions", ok_statuses=(200,))
    return r.json()


async def delete_session(session_id: str) -> None:
    await _request("DELETE", f"/sessions/{session_id}", ok_statuses=(204, 404))


async def execute_actions_email(sub: str, actions: list[str], lifespan_s: int = 3600) -> None:
    await _request(
        "PUT",
        f"/users/{sub}/execute-actions-email",
        params={"lifespan": str(lifespan_s)},
        json_body=actions,
        ok_statuses=(204,),
    )


def user_locale(rep: dict[str, Any]) -> str:
    attrs = rep.get("attributes")
    if isinstance(attrs, dict):
        vals = attrs.get("locale")
        if isinstance(vals, list) and vals and vals[0] in _SUPPORTED_LOCALES:
            return str(vals[0])
    return "vi"
