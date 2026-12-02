import base64
import json
import uuid

import jwt
import pytest

from account_service.settings import settings


@pytest.fixture
def gateway(monkeypatch):
    monkeypatch.setattr(settings, "trust_gateway_headers", True)
    monkeypatch.setattr(settings, "gateway_key", "gw-key")
    monkeypatch.setattr(settings, "internal_service_key", "svc-key")


def _payload(token: str) -> dict:
    """What Envoy's jwt_authn forwards after verifying the token: its payload, base64url."""
    claims = jwt.decode(token, options={"verify_signature": False})
    return {
        "x-jwt-payload": base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    }


def _via_gateway(me, **extra):
    return {
        "x-gateway-key": "gw-key",
        "x-account-id": str(me.user_id),
        "x-home-id": str(me.home_id),
        "x-home-role": "owner",
        "x-home-detail": "full",
        **extra,
    }


async def test_authz_describes_a_member_and_provisions_a_first_login(
    client, make_member, make_token, gateway
):
    me = await make_member()
    svc = {"x-service-key": "svc-key"}
    r = await client.get(
        "/api/v1/internal/authz/api/v1/homes/current", headers={**svc, **_payload(me.token)}
    )
    assert r.status_code == 200
    assert r.headers["x-account-id"] == str(me.user_id)
    assert r.headers["x-home-id"] == str(me.home_id)
    assert (r.headers["x-home-role"], r.headers["x-home-owner"]) == ("owner", "true")
    assert set(r.headers["x-consents"].split(",")) == {"wappi", "voice"}
    new = _payload(make_token(roles=["admin"]))
    r = await client.post("/api/v1/internal/authz/api/v1/users/me", headers={**svc, **new})
    assert r.status_code == 200 and uuid.UUID(r.headers["x-account-id"])
    assert r.headers["x-home-id"] == "none" and r.headers["x-user-roles"] == "admin"


async def test_authz_refuses_a_missing_key_a_bad_token_and_a_foreign_client(
    client, make_token, gateway
):
    ok = _payload(make_token())
    url = "/api/v1/internal/authz/x"
    assert (await client.get(url, headers=ok)).status_code == 403
    assert (await client.get(url, headers={"x-service-key": "svc-key"})).status_code == 401
    garbage = {"x-service-key": "svc-key", "x-jwt-payload": "not-base64-json"}
    assert (await client.get(url, headers=garbage)).status_code == 401
    other = _payload(make_token(azp="some-other-client"))
    assert (await client.get(url, headers={"x-service-key": "svc-key", **other})).status_code == 401


async def test_a_deactivated_account_is_refused_by_the_header_path_and_by_authz(
    client, make_member, gateway
):
    from sqlalchemy import text

    from account_service.database import SessionLocal

    me = await make_member()
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("UPDATE public.tb_users SET is_active = false WHERE id = :u"), {"u": me.user_id}
        )
    # Home routes trust the header (ext_authz refuses an inactive account); user routes look.
    r = await client.get("/api/v1/users/me", headers=_via_gateway(me))
    assert (r.status_code, r.json()["code"]) == (403, "inactive_user")
    svc = {"x-service-key": "svc-key", **_payload(me.token)}
    r = await client.get("/api/v1/internal/authz/x", headers=svc)
    assert (r.status_code, r.json()["code"]) == (403, "inactive_user")


async def test_the_admin_role_comes_from_the_gateway_header(client, make_member, gateway):
    me = await make_member()
    h = _via_gateway(me)
    assert (await client.get("/api/v1/users", headers=h)).status_code == 403
    r = await client.get("/api/v1/users", headers={**h, "x-user-roles": "user,admin"})
    assert r.status_code == 200


@pytest.mark.parametrize(
    ("home_ai", "member_detail", "path", "want"),
    [
        ("hourly", "full", "copilot/chat", "hourly"),
        ("hourly", "daily", "copilot/chat", "daily"),
        ("daily", "full", "copilot/chat", "daily"),
        (None, "full", "copilot/chat", "daily"),
        ("hourly", "full", "homes/current", "full"),  # other services keep the member's level
    ],
)
async def test_authz_sends_wappis_effective_level_toward_copilot(
    client, make_member, gateway, home_ai, member_detail, path, want
):
    from sqlalchemy import text

    from account_service.database import SessionLocal

    me = await make_member(ai_detail=home_ai)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("UPDATE public.tb_home_member SET detail = :d WHERE user_id = :u"),
            {"d": member_detail, "u": me.user_id},
        )
    svc = {"x-service-key": "svc-key", **_payload(me.token)}
    r = await client.get(f"/api/v1/internal/authz/api/v1/{path}", headers=svc)
    assert (r.status_code, r.headers["x-home-detail"]) == (200, want)


async def test_authz_toward_copilot_fails_closed_when_energy_is_down(
    client, make_member, gateway, energy
):
    me = await make_member(ai_detail="hourly")
    energy.down = True
    svc = {"x-service-key": "svc-key", **_payload(me.token)}
    r = await client.get("/api/v1/internal/authz/api/v1/copilot/chat", headers=svc)
    assert (r.status_code, r.headers["x-home-detail"]) == (200, "daily")
