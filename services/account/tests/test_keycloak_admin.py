import json

import httpx
import pytest

from account_service.services import keycloak_admin
from account_service.settings import settings
from account_service.utils.exceptions import AccountAdminUnavailableError


async def test_token_is_fetched_once_and_reused(kc_admin):
    await keycloak_admin.get_user("sub-1")
    await keycloak_admin.credentials("sub-1")

    token_calls = [r for r in kc_admin.calls if str(r.url).endswith("/token")]
    assert len(token_calls) == 1
    body = token_calls[0].content.decode()
    assert "grant_type=client_credentials" in body
    assert "client_id=wattprint-account-admin" in body


async def test_expired_or_refused_token_is_fetched_again(kc_admin):
    kc_admin.fail_next_auth = True
    rep = await keycloak_admin.get_user("sub-1")
    assert rep["id"] == "sub-1"

    token_calls = [r for r in kc_admin.calls if str(r.url).endswith("/token")]
    assert len(token_calls) == 2


async def test_empty_secret_is_unavailable(kc_admin, monkeypatch):
    monkeypatch.setattr(settings, "account_admin_client_secret", "")
    with pytest.raises(AccountAdminUnavailableError):
        await keycloak_admin.get_user("sub-1")
    assert kc_admin.calls == []


async def test_update_user_puts_the_whole_representation(kc_admin):
    kc_admin.users["sub-1"] = {
        "id": "sub-1",
        "username": "a@example.com",
        "email": "a@example.com",
        "emailVerified": True,
        "firstName": "Old",
        "lastName": "Name",
        "attributes": {"locale": ["en"]},
    }
    await keycloak_admin.update_user("sub-1", {"firstName": "A"})

    puts = [r for r in kc_admin.calls if r.method == "PUT" and r.url.path.endswith("/users/sub-1")]
    assert len(puts) == 1
    payload = json.loads(puts[0].content)
    assert payload["firstName"] == "A"
    assert payload["lastName"] == "Name"
    assert payload["attributes"]["locale"] == ["en"]


async def test_reset_password_policy_refusal(kc_admin):
    kc_admin.password_error = (
        "invalidPasswordMinLengthMessage",
        "Invalid password: minimum length 12.",
    )
    with pytest.raises(keycloak_admin.PasswordPolicyError) as exc_info:
        await keycloak_admin.reset_password("sub-1", "short")
    assert exc_info.value.message == "Invalid password: minimum length 12."


def test_user_locale_defaults_to_vi():
    assert keycloak_admin.user_locale({}) == "vi"
    assert keycloak_admin.user_locale({"attributes": {"locale": ["en"]}}) == "en"
    assert keycloak_admin.user_locale({"attributes": {"locale": ["fr"]}}) == "vi"


async def test_delete_session_treats_404_as_done(kc_admin):
    kc_admin.delete_session_status = 404
    await keycloak_admin.delete_session("missing-sid")


async def test_network_error_is_unavailable(kc_admin):
    kc_admin.down = True
    with pytest.raises(AccountAdminUnavailableError):
        await keycloak_admin.sessions("sub-1")


async def test_server_error_is_unavailable(kc_admin, monkeypatch):
    def fail(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    monkeypatch.setattr(keycloak_admin, "_transport", httpx.MockTransport(fail))
    with pytest.raises(AccountAdminUnavailableError):
        await keycloak_admin.get_user("sub-1")
