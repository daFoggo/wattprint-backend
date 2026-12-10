"""FCM HTTP v1 sender using service-account or Application Default Credentials JSON.

Uses already-installed pyjwt + httpx (no extra dependency): supports service_account,
authorized_user (with quota_project_id -> x-goog-user-project) and impersonated_service_account
ADC files. Quietly disabled when FCM_PROJECT_ID or the credentials file is unset/empty.
"""

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
import jwt

from notification_service.settings import settings

FCM_SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
DEFAULT_TOKEN_URI = "https://oauth2.googleapis.com/token"
TIMEOUT_S = 10

_transport: httpx.AsyncBaseTransport | None = None  # tests put a MockTransport here
_token_cache: dict[tuple[str, int], tuple[str, str | None, float]] = {}


class FcmRefusedError(Exception):
    """Non-success response from Google OAuth or FCM; carries no secrets or tokens."""


def _credentials_path() -> Path | None:
    raw = settings.fcm_credentials_file or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if not raw:
        return None
    path = Path(raw)
    if not path.is_file() or path.stat().st_size == 0:
        return None
    return path


def is_enabled() -> bool:
    return bool(settings.fcm_project_id and _credentials_path())


async def _refresh_authorized_user(client: httpx.AsyncClient, creds: dict) -> tuple[str, float]:
    r = await client.post(
        creds.get("token_uri") or DEFAULT_TOKEN_URI,
        data={
            "grant_type": "refresh_token",
            "client_id": creds["client_id"],
            "client_secret": creds["client_secret"],
            "refresh_token": creds["refresh_token"],
        },
    )
    if r.status_code != 200:
        raise FcmRefusedError
    body = r.json()
    return body["access_token"], time.monotonic() + float(body.get("expires_in", 3600))


async def _exchange_token(client: httpx.AsyncClient, creds: dict) -> tuple[str, str | None, float]:
    kind = creds.get("type")
    quota_project = creds.get("quota_project_id") or None
    if kind == "service_account":
        now_ts = int(time.time())
        token_uri = creds.get("token_uri") or DEFAULT_TOKEN_URI
        assertion = jwt.encode(
            {
                "iss": creds["client_email"],
                "scope": FCM_SCOPE,
                "aud": token_uri,
                "iat": now_ts,
                "exp": now_ts + 3600,
            },
            creds["private_key"],
            algorithm="RS256",
        )
        r = await client.post(
            token_uri,
            data={
                "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                "assertion": assertion,
            },
        )
        if r.status_code != 200:
            raise FcmRefusedError
        body = r.json()
        return (
            body["access_token"],
            quota_project,
            time.monotonic() + float(body.get("expires_in", 3600)),
        )
    if kind == "authorized_user":
        token, exp = await _refresh_authorized_user(client, creds)
        return token, quota_project, exp
    if kind == "impersonated_service_account":
        src_token, _ = await _refresh_authorized_user(client, creds["source_credentials"])
        r = await client.post(
            creds["service_account_impersonation_url"],
            headers={"Authorization": f"Bearer {src_token}"},
            json={
                "delegates": creds.get("delegates", []),
                "scope": [FCM_SCOPE],
                "lifetime": "3600s",
            },
        )
        if r.status_code != 200:
            raise FcmRefusedError
        body = r.json()
        ttl = 3000.0
        if expire_time := body.get("expireTime"):
            dt = datetime.fromisoformat(expire_time.replace("Z", "+00:00"))
            ttl = max(0.0, (dt - datetime.now(UTC)).total_seconds())
        return body["accessToken"], quota_project, time.monotonic() + ttl
    raise FcmRefusedError


async def _access_token(client: httpx.AsyncClient) -> tuple[str, str | None]:
    path = _credentials_path()
    if path is None:
        raise FcmRefusedError
    key = (str(path), path.stat().st_mtime_ns)
    cached = _token_cache.get(key)
    if cached and cached[2] - 60 > time.monotonic():
        return cached[0], cached[1]
    try:
        creds = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise FcmRefusedError from exc
    token, quota_project, exp = await _exchange_token(client, creds)
    _token_cache[key] = (token, quota_project, exp)
    return token, quota_project


def _is_invalid_token(r: httpx.Response) -> bool:
    """Only errors about this token. A wrong project or URL (SENDER_ID_MISMATCH, bare 404) keeps it,
    or one config mistake would delete every phone."""
    if r.status_code not in (400, 404):
        return False
    try:
        err = r.json().get("error", {})
    except ValueError:
        return False
    if any(d.get("errorCode") == "UNREGISTERED" for d in err.get("details", [])):
        return True
    return r.status_code == 400 and "registration token" in str(err.get("message", "")).lower()


async def send_push(token: str, title: str, body: str, data: dict[str, str]) -> str:
    """Deliver one FCM HTTP v1 message. Returns 'ok' or 'unregistered'; raises on retryable err."""
    async with httpx.AsyncClient(transport=_transport, timeout=TIMEOUT_S) as client:
        access_token, quota_project = await _access_token(client)
        headers = {"Authorization": f"Bearer {access_token}"}
        if quota_project:
            headers["x-goog-user-project"] = quota_project
        base = settings.fcm_api_url.rstrip("/")
        url = f"{base}/v1/projects/{settings.fcm_project_id}/messages:send"
        r = await client.post(
            url,
            headers=headers,
            json={
                "message": {
                    "token": token,
                    "notification": {"title": title, "body": body},
                    "data": data,
                    "android": {"priority": "high"},
                }
            },
        )
    if r.status_code == 200:
        return "ok"
    if _is_invalid_token(r):
        return "unregistered"
    if r.status_code == 401:
        _token_cache.clear()  # revoked: the next try fetches a new one
    raise FcmRefusedError
