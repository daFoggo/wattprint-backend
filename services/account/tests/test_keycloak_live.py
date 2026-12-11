"""Live checks against the running Keycloak realm (`wattprint-account-admin`).

Skipped by default (unit runs and CI never reach Keycloak). Run with:
  KEYCLOAK_LIVE=1 ACCOUNT_ADMIN_CLIENT_SECRET=... WATTPRINT_WEB_CLIENT_SECRET=...
  docker compose exec -T -e KEYCLOAK_LIVE=1 -e ACCOUNT_ADMIN_CLIENT_SECRET \
    -e WATTPRINT_WEB_CLIENT_SECRET api pytest -q services/account/tests/test_keycloak_live.py
"""

import base64
import hashlib
import os
import re
import secrets
import time
import urllib.parse
from contextlib import asynccontextmanager

import httpx
import pytest
from jwt import PyJWKClient

from account_service.services import keycloak_admin
from account_service.services import token as security
from account_service.settings import settings

pytestmark = [
    pytest.mark.keycloak_live,
    pytest.mark.skipif(
        os.environ.get("KEYCLOAK_LIVE") != "1" or not os.environ.get("ACCOUNT_ADMIN_CLIENT_SECRET"),
        reason="set KEYCLOAK_LIVE=1 and ACCOUNT_ADMIN_CLIENT_SECRET to run live Keycloak checks",
    ),
]


@pytest.fixture(autouse=True)
def fake_jwks(monkeypatch):
    """Override conftest's fake_jwks so live tests verify tokens against the running Keycloak."""
    monkeypatch.setattr(
        security,
        "_jwks",
        PyJWKClient(settings.jwks_url, cache_keys=True, lifespan=3600, timeout=5),
    )
    monkeypatch.setattr(
        settings, "account_admin_client_secret", os.environ.get("ACCOUNT_ADMIN_CLIENT_SECRET", "")
    )
    if web_secret := os.environ.get("WATTPRINT_WEB_CLIENT_SECRET"):
        monkeypatch.setattr(settings, "wattprint_web_client_secret", web_secret)
    monkeypatch.setattr(keycloak_admin, "_transport", None)
    keycloak_admin._reset_token_cache()
    yield
    keycloak_admin._reset_token_cache()


async def _password_grant(email: str, password: str) -> httpx.Response:
    async with httpx.AsyncClient(timeout=10) as client:
        return await client.post(
            settings.token_url,
            data={
                "grant_type": "password",
                "client_id": "wattprint-web",
                "client_secret": settings.wattprint_web_client_secret,
                "username": email,
                "password": password,
                "scope": "openid profile email roles",
            },
        )


async def _refresh_grant(refresh_token: str) -> httpx.Response:
    async with httpx.AsyncClient(timeout=10) as client:
        return await client.post(
            settings.token_url,
            data={
                "grant_type": "refresh_token",
                "client_id": "wattprint-web",
                "client_secret": settings.wattprint_web_client_secret,
                "refresh_token": refresh_token,
            },
        )


@asynccontextmanager
async def _throwaway_user():
    email = f"live-{secrets.token_hex(6)}@example.com"
    password = f"Live-{secrets.token_hex(6)}-Aa1!"
    r = await keycloak_admin._request(
        "POST",
        "/users",
        json_body={
            "username": email,
            "email": email,
            "firstName": "Live",
            "lastName": "Check",
            "enabled": True,
            "emailVerified": True,
            "credentials": [{"type": "password", "value": password, "temporary": False}],
        },
        ok_statuses=(201,),
    )
    sub = r.headers["Location"].rsplit("/", 1)[-1]
    try:
        yield sub, email, password
    finally:
        await keycloak_admin._request("DELETE", f"/users/{sub}", ok_statuses=(204, 404))


async def test_admin_reset_applies_the_password_policy():
    async with _throwaway_user() as (sub, _email, _pw):
        with pytest.raises(keycloak_admin.PasswordPolicyError):
            await keycloak_admin.reset_password(sub, "short")
        await keycloak_admin.reset_password(sub, "Strong-Pass-2026!#")


async def _auth_code_grant(email: str, password: str) -> dict:
    """Authorization Code + PKCE flow (prompt=login, max_age=0), matching web and mobile sign-in."""
    auth_base = settings.token_url.removesuffix("/token")
    verifier = secrets.token_urlsafe(32)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    )
    redirect_uri = "http://localhost:11092/auth/callback"
    async with httpx.AsyncClient(timeout=10) as client:
        ar = await client.get(
            f"{auth_base}/auth",
            params={
                "client_id": "wattprint-web",
                "response_type": "code",
                "redirect_uri": redirect_uri,
                "scope": "openid profile email roles",
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "prompt": "login",
                "max_age": "0",
            },
            follow_redirects=False,
        )
        assert ar.status_code == 200, ar.text
        match = re.search(r'"loginAction"\s*:\s*"([^"]+)"', ar.text)
        assert match, "loginAction not found in Keycloak login page"
        internal_origin = auth_base.split("/realms/")[0]
        public_origin = settings.keycloak_issuer.split("/realms/")[0]
        action = (
            match.group(1)
            .replace("\\u0026", "&")
            .replace("&amp;", "&")
            .replace(public_origin, internal_origin)
        )
        lr = await client.post(
            action,
            data={"username": email, "password": password},
            follow_redirects=False,
        )
        assert lr.status_code in (302, 303), lr.text
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(lr.headers["location"]).query)
        code = qs["code"][0]
        tr = await client.post(
            settings.token_url,
            data={
                "grant_type": "authorization_code",
                "client_id": "wattprint-web",
                "client_secret": settings.wattprint_web_client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
                "code_verifier": verifier,
            },
        )
        assert tr.status_code == 200, tr.text
        return tr.json()


async def test_access_token_has_sid_and_auth_time():
    async with _throwaway_user() as (_sub, email, password):
        tokens = await _auth_code_grant(email, password)
        claims = security.decode_access_token(tokens["access_token"])
        assert isinstance(claims.get("sid"), str) and claims["sid"]
        assert isinstance(claims.get("auth_time"), int)
        assert abs(time.time() - claims["auth_time"]) <= 60


async def test_manage_users_lists_and_deletes_sessions():
    async with _throwaway_user() as (sub, email, password):
        r = await _password_grant(email, password)
        assert r.status_code == 200, r.text
        tokens = r.json()
        claims = security.decode_access_token(tokens["access_token"])
        sid = claims["sid"]

        active = await keycloak_admin.sessions(sub)
        assert any(s["id"] == sid for s in active)

        await keycloak_admin.delete_session(sid)
        refreshed = await _refresh_grant(tokens["refresh_token"])
        assert refreshed.status_code == 400
        assert refreshed.json().get("error") == "invalid_grant"


async def test_email_change_moves_the_username():
    async with _throwaway_user() as (sub, _email, _pw):
        new_email = f"moved-{secrets.token_hex(6)}@example.com"
        await keycloak_admin.update_user(sub, {"email": new_email, "emailVerified": True})
        rep = await keycloak_admin.get_user(sub)
        assert rep["email"] == new_email
        assert rep["username"] == new_email


async def test_single_word_name_needs_no_profile_update():
    async with _throwaway_user() as (sub, email, password):
        await keycloak_admin.update_user(sub, {"firstName": "An", "lastName": ""})
        rep = await keycloak_admin.get_user(sub)
        assert rep.get("requiredActions") == []
        r = await _password_grant(email, password)
        assert r.status_code == 200, r.text


async def test_unknown_email_lookup_is_empty():
    assert await keycloak_admin.find_by_email(f"nobody-{secrets.token_hex(6)}@example.com") == []


async def test_prohibited_name_characters_raise_user_validation_error():
    async with _throwaway_user() as (sub, _email, _pw):
        with pytest.raises(keycloak_admin.UserValidationError) as exc_info:
            await keycloak_admin.update_user(
                sub, {"firstName": "Hùng &", "lastName": "Lan"}, allow_400=True
            )
        assert exc_info.value.message == "error-person-name-invalid-character"
