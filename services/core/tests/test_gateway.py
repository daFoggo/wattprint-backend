import uuid

import pytest

from app.config import settings


@pytest.fixture
def gateway(monkeypatch):
    monkeypatch.setattr(settings, "trust_gateway_headers", True)
    monkeypatch.setattr(settings, "gateway_key", "gw-key")
    monkeypatch.setattr(settings, "internal_service_key", "svc-key")


def _via_gateway(me, **extra):
    return {
        "x-gateway-key": "gw-key",
        "x-account-id": str(me.user_id),
        "x-home-id": str(me.home_id),
        "x-home-role": "owner",
        "x-home-detail": "full",
        **extra,
    }


async def test_gateway_headers_name_the_caller_without_a_token(client, make_member, gateway):
    me = await make_member()
    r = await client.get("/api/v1/homes/current", headers=_via_gateway(me))
    assert r.status_code == 200 and r.json()["id"] == str(me.home_id)


async def test_headers_are_ignored_without_the_gateway_key_or_the_switch(
    client, make_member, gateway, monkeypatch
):
    me = await make_member()
    forged = {**_via_gateway(me), "x-gateway-key": "guess"}
    assert (await client.get("/api/v1/homes/current", headers=forged)).status_code == 401
    monkeypatch.setattr(settings, "trust_gateway_headers", False)
    assert (await client.get("/api/v1/homes/current", headers=_via_gateway(me))).status_code == 401


async def test_gateway_without_a_home_is_home_not_found(client, gateway):
    h = {"x-gateway-key": "gw-key", "x-account-id": str(uuid.uuid4()), "x-home-id": "none"}
    r = await client.get("/api/v1/homes/current", headers=h)
    assert r.status_code == 404 and r.json()["code"] == "home_not_found"


async def test_a_viewer_header_cannot_write(client, make_member, gateway):
    me = await make_member(role="viewer")
    h = _via_gateway(me, **{"x-home-role": "viewer"})
    r = await client.patch("/api/v1/homes/current", headers=h, json={"name": "x"})
    assert r.status_code == 403 and r.json()["code"] == "home_read_only"


async def test_every_route_but_the_public_ones_needs_the_gateway_identity(client):
    """A route added without its identity dependency fails here."""
    import re

    from app.main import app

    public = {("GET", "/api/v1/health"): 200, ("GET", "/api/v1/homes/provinces"): 200}
    for path, ops in app.openapi()["paths"].items():
        for method in ops:
            url = re.sub(r"\{[^}]+\}", str(uuid.uuid4()), path)
            r = await client.request(method.upper(), url)
            assert r.status_code == public.get((method.upper(), path), 401), (method, path)
