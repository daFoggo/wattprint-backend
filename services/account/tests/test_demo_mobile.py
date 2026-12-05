"""Demo guests for the mobile app: no dashboard secret, and refresh/logout done on its behalf."""

import uuid

import jwt
import pytest
from sqlalchemy import text

from account_service.database import SessionLocal
from account_service.services import demo
from account_service.settings import settings

pytestmark = pytest.mark.usefixtures("notification_erase", "seeded", "no_guests")
URL = "/api/v1/demo/homes/2/guest/mobile"
REFRESH = "/api/v1/demo/guest/refresh"
LOGOUT = "/api/v1/demo/guest/logout"


def refresh_token(sub: str) -> str:
    return jwt.encode({"sub": sub, "typ": "Refresh"}, "k" * 32, algorithm="HS256")


async def provision(sub: str, state: str = "ACTIVE", channel: str = "mobile") -> None:
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_guest_provision (username, sub, state, channel) "
                "VALUES (:n, :s, :t, :c)"
            ),
            {"n": f"guest-{sub}@guest.wattprint.local", "s": sub, "t": state, "c": channel},
        )


async def channels() -> list[str]:
    async with SessionLocal() as s:
        return list(await s.scalars(text("SELECT channel FROM public.tb_guest_provision")))


async def test_a_mobile_guest_needs_no_secret_and_is_recorded_as_mobile(client, keycloak):
    r = await client.post(URL)
    assert r.status_code == 200, r.text
    assert r.json()["refresh_token"] == "ref"
    assert await channels() == ["mobile"]


async def test_a_web_guest_is_recorded_as_web(client, keycloak):
    headers = {"X-Demo-Secret": "web-secret"}
    assert (await client.post("/api/v1/demo/homes/2/guest", headers=headers)).status_code == 200
    assert await channels() == ["web"]


async def test_mobile_guests_have_their_own_cap(client, keycloak, monkeypatch):
    monkeypatch.setattr(demo, "MOBILE_GUESTS_MAX", 1)
    await provision(str(uuid.uuid4()), channel="web")  # does not take a mobile place
    assert (await client.post(URL)).status_code == 200
    r = await client.post(URL)
    assert (r.status_code, r.json()["code"]) == (503, "demo_full")
    headers = {"X-Demo-Secret": "web-secret"}
    assert (await client.post("/api/v1/demo/homes/2/guest", headers=headers)).status_code == 200


async def test_the_mobile_limit_ignores_headers_the_caller_made_up(client, keycloak, monkeypatch):
    monkeypatch.setattr(demo, "GUESTS_PER_VISITOR", 1)
    assert (await client.post(URL, headers={"X-Demo-Visitor": "a"})).status_code == 200
    r = await client.post(URL, headers={"X-Demo-Visitor": "b", "X-Client-IP": "198.51.100.9"})
    assert (r.status_code, r.json()["code"]) == (429, "demo_rate_limited")


async def test_behind_the_gateway_the_limit_is_per_client_ip(client, keycloak, monkeypatch):
    monkeypatch.setattr(demo, "GUESTS_PER_VISITOR", 1)
    monkeypatch.setattr(settings, "trust_gateway_headers", True)
    monkeypatch.setattr(settings, "gateway_key", "gw-key")

    async def post(ip):
        headers = {"X-Gateway-Key": "gw-key", "X-Client-IP": ip}
        return (await client.post(URL, headers=headers)).status_code

    assert [await post("203.0.113.7"), await post("203.0.113.7")] == [200, 429]
    assert await post("198.51.100.9") == 200


async def test_an_active_guest_is_refreshed_with_the_web_clients_secret(client, keycloak):
    sub = str(uuid.uuid4())
    await provision(sub)
    token = refresh_token(sub)
    r = await client.post(REFRESH, data={"refresh_token": token, "client_id": "wattprint-mobile"})
    assert r.status_code == 200, r.text
    assert r.json()["access_token"] == "new-access"
    [call] = keycloak.calls
    assert call.url.path.endswith("/token")
    assert dict(httpx_form(call)) == {
        "grant_type": "refresh_token",
        "client_id": "wattprint-web",
        "client_secret": "web-secret",
        "refresh_token": token,
    }


def httpx_form(request):
    from urllib.parse import parse_qsl

    return parse_qsl(request.content.decode())


@pytest.mark.parametrize("url", [REFRESH, LOGOUT])
@pytest.mark.parametrize("state", [None, "PROVISIONING", "ORPHAN", "EXPIRING"])
async def test_only_an_active_guest_reaches_keycloak(client, keycloak, url, state):
    sub = str(uuid.uuid4())  # None: a real account, never in the guest table
    if state:
        await provision(sub, state)
    r = await client.post(url, data={"refresh_token": refresh_token(sub)})
    assert (r.status_code, r.json()["error"], r.json()["code"]) == (400, *["invalid_grant"] * 2)
    assert keycloak.calls == []


@pytest.mark.parametrize("url", [REFRESH, LOGOUT])
@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"refresh_token=",
        b"refresh_token=not-a-jwt",
        b"\xff\xfe",
        f"refresh_token={jwt.encode({'typ': 'Refresh'}, 'k' * 32)}".encode(),  # no sub
    ],
)
async def test_a_body_with_no_usable_token_is_invalid_grant(client, keycloak, url, body):
    r = await client.post(url, content=body)
    assert (r.status_code, r.json()["error"]) == (400, "invalid_grant")
    assert keycloak.calls == []


@pytest.mark.parametrize(
    ("status", "error", "want"),
    [
        (400, "invalid_grant", (400, "invalid_grant")),
        (401, "unauthorized_client", (503, "demo_unavailable")),  # our mistake: keep the session
        (500, "unknown_error", (503, "demo_unavailable")),
    ],
)
async def test_keycloaks_refusal_ends_the_session_only_on_invalid_grant(
    client, keycloak, status, error, want
):
    sub = str(uuid.uuid4())
    await provision(sub)
    keycloak.refuse_session = (status, error)
    for url in (REFRESH, LOGOUT):
        r = await client.post(url, data={"refresh_token": refresh_token(sub)})
        assert (r.status_code, r.json()["code"]) == want, url


@pytest.mark.parametrize("url", [REFRESH, LOGOUT])
async def test_keycloak_down_is_503(client, keycloak, url):
    sub = str(uuid.uuid4())
    await provision(sub)
    keycloak.down = True
    r = await client.post(url, data={"refresh_token": refresh_token(sub)})
    assert (r.status_code, r.json()["code"]) == (503, "demo_unavailable")


async def test_logout_closes_the_guests_keycloak_session(client, keycloak):
    sub = str(uuid.uuid4())
    await provision(sub)
    token = refresh_token(sub)
    r = await client.post(LOGOUT, data={"refresh_token": token})
    assert (r.status_code, r.content) == (204, b"")
    [call] = keycloak.calls
    assert call.url.path.endswith("/logout")
    assert dict(httpx_form(call))["refresh_token"] == token
