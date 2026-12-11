# Permission matrix of the account service's routes x seven actors (spec R4.6): one expected
# status per cell. Core's routes have theirs in services/core/tests/test_permissions.py.

import httpx
import pytest
from sqlalchemy import text

from account_service.database import SessionLocal
from account_service.main import app
from account_service.services import demo
from account_service.settings import settings

ACTORS = ("anonymous", "other_owner", "viewer", "daily_member", "member", "owner", "admin")
RUN_ORDER = ("anonymous", "other_owner", "viewer", "daily_member", "member", "admin", "owner")

REQUESTS: dict[tuple[str, str], dict] = {
    ("GET", "/api/v1/health"): {},
    ("GET", "/api/v1/users/me"): {},
    ("PATCH", "/api/v1/users/me"): {"json": {"full_name": "Updated Name"}},
    ("DELETE", "/api/v1/users/me"): {},
    ("GET", "/api/v1/users/me/account"): {},
    ("GET", "/api/v1/users/me/sessions"): {},
    ("DELETE", "/api/v1/users/me/sessions/{session_id}"): {},
    ("POST", "/api/v1/users/me/sessions/sign-out-others"): {},
    ("POST", "/api/v1/users/me/step-up"): {"json": {"purpose": "password"}},
    ("POST", "/api/v1/users/me/step-up/verify"): {
        "json": {"purpose": "password", "code": "000000"}
    },
    ("PUT", "/api/v1/users/me/password"): {"json": {"new_password": "Strong-Password-2026!"}},
    ("POST", "/api/v1/users/me/email"): {"json": {"new_email": "new@example.com"}},
    ("POST", "/api/v1/users/me/email/confirm"): {"json": {"code": "000000"}},
    ("DELETE", "/api/v1/users/me/identities/google"): {},
    ("DELETE", "/api/v1/users/me/totp"): {},
    ("POST", "/api/v1/users/password-reset"): {"json": {"email": "not-an-email"}},
    ("GET", "/api/v1/users"): {},
    ("GET", "/api/v1/users/me/consents"): {},
    ("PUT", "/api/v1/users/me/consents/{purpose}"): {"json": {"granted": True}},
    ("GET", "/api/v1/users/me/outbound"): {},
    ("GET", "/api/v1/demo/homes"): {},
    ("POST", "/api/v1/demo/homes/{key}/view"): {},
    ("POST", "/api/v1/demo/homes/{key}/guest"): {},
    ("POST", "/api/v1/demo/homes/{key}/guest/mobile"): {},
    ("POST", "/api/v1/demo/guest/refresh"): {},
    ("POST", "/api/v1/demo/guest/logout"): {},
    ("POST", "/api/v1/homes/current/invites"): {},
    ("POST", "/api/v1/homes/invites/accept"): {"json": {"code": "NOSUCHCODE"}},
    ("GET", "/api/v1/homes/current/members"): {},
    ("PATCH", "/api/v1/homes/current/members/{user_id}"): {"json": {"detail": "full"}},
    ("DELETE", "/api/v1/homes/current/members/{user_id}"): {},
    ("DELETE", "/api/v1/homes/current/membership"): {},
}

EXPECTED: dict[tuple[str, str], tuple[int, ...]] = {
    ("GET", "/api/v1/health"): (200, 200, 200, 200, 200, 200, 200),
    ("GET", "/api/v1/demo/homes"): (200, 200, 200, 200, 200, 200, 200),
    ("POST", "/api/v1/demo/homes/{key}/guest"): (403, 403, 403, 403, 403, 403, 403),
    ("POST", "/api/v1/demo/homes/{key}/guest/mobile"): (404, 404, 404, 404, 404, 404, 404),
    ("POST", "/api/v1/demo/guest/refresh"): (400, 400, 400, 400, 400, 400, 400),
    ("POST", "/api/v1/demo/guest/logout"): (400, 400, 400, 400, 400, 400, 400),
    ("POST", "/api/v1/demo/homes/{key}/view"): (401, 404, 404, 404, 404, 404, 404),
    ("GET", "/api/v1/users"): (401, 403, 403, 403, 403, 403, 200),
    ("DELETE", "/api/v1/users/me"): (401, 403, 403, 403, 403, 403, 403),
    ("GET", "/api/v1/users/me"): (401, 200, 200, 200, 200, 200, 200),
    ("PATCH", "/api/v1/users/me"): (401, 200, 200, 200, 200, 200, 200),
    ("GET", "/api/v1/users/me/account"): (401, 200, 200, 200, 200, 200, 200),
    ("GET", "/api/v1/users/me/sessions"): (401, 200, 200, 200, 200, 200, 200),
    ("DELETE", "/api/v1/users/me/sessions/{session_id}"): (401, 404, 404, 404, 404, 404, 404),
    ("POST", "/api/v1/users/me/sessions/sign-out-others"): (401, 204, 204, 204, 204, 204, 204),
    ("POST", "/api/v1/users/me/step-up"): (401, 202, 202, 202, 202, 202, 202),
    ("POST", "/api/v1/users/me/step-up/verify"): (401, 400, 400, 400, 400, 400, 400),
    ("PUT", "/api/v1/users/me/password"): (401, 403, 403, 403, 403, 403, 403),
    ("POST", "/api/v1/users/me/email"): (401, 403, 403, 403, 403, 403, 403),
    ("POST", "/api/v1/users/me/email/confirm"): (401, 400, 400, 400, 400, 400, 400),
    ("DELETE", "/api/v1/users/me/identities/google"): (401, 403, 403, 403, 403, 403, 403),
    ("DELETE", "/api/v1/users/me/totp"): (401, 403, 403, 403, 403, 403, 403),
    ("POST", "/api/v1/users/password-reset"): (422, 422, 422, 422, 422, 422, 422),
    ("GET", "/api/v1/users/me/consents"): (401, 200, 200, 200, 200, 200, 200),
    ("PUT", "/api/v1/users/me/consents/{purpose}"): (401, 200, 200, 200, 200, 200, 200),
    ("GET", "/api/v1/users/me/outbound"): (401, 200, 200, 200, 200, 200, 200),
    ("POST", "/api/v1/homes/current/invites"): (401, 201, 403, 403, 403, 201, 404),
    ("POST", "/api/v1/homes/invites/accept"): (401, 404, 404, 404, 404, 404, 404),
    ("GET", "/api/v1/homes/current/members"): (401, 200, 403, 200, 200, 200, 404),
    ("PATCH", "/api/v1/homes/current/members/{user_id}"): (401, 404, 403, 403, 403, 204, 404),
    ("DELETE", "/api/v1/homes/current/members/{user_id}"): (401, 404, 403, 403, 403, 204, 404),
    ("DELETE", "/api/v1/homes/current/membership"): (401, 403, 403, 204, 204, 403, 404),
}


@pytest.fixture
def stubs(monkeypatch, kc_admin, mailbox):
    """No call leaves the test: Keycloak and mail answer locally."""

    def keycloak(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":  # the service account signs in
            return httpx.Response(200, json={"access_token": "t"})
        return httpx.Response(204)

    monkeypatch.setattr(settings, "demo_admin_client_secret", "test-admin-secret")
    monkeypatch.setattr(demo, "_transport", httpx.MockTransport(keycloak))


@pytest.fixture
async def world(client, make_member, make_token, stubs):
    """Home A: an owner, a member, a daily member, a viewer. Home B's owner. An admin. No token."""
    owner = await make_member("owner")
    member = await make_member("member", home_id=owner.home_id)
    daily = await make_member("member", home_id=owner.home_id)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("UPDATE public.tb_home_member SET detail = 'daily' WHERE user_id = :u"),
            {"u": daily.user_id},
        )
    viewer = await make_member("viewer", home_id=owner.home_id)
    other = await make_member("owner")
    admin = {"Authorization": f"Bearer {make_token(roles=['admin'])}"}
    assert (await client.get("/api/v1/users/me", headers=admin)).status_code == 200
    ids = {
        "key": "not-a-demo-home",
        "purpose": "wappi",
        "user_id": member.user_id,
        "session_id": "no-such-session",
    }
    headers = {
        "anonymous": {},
        "other_owner": other.headers,
        "viewer": viewer.headers,
        "daily_member": daily.headers,
        "member": member.headers,
        "owner": owner.headers,
        "admin": admin,
    }
    return headers, {k: str(v) for k, v in ids.items()}


def test_every_operation_has_a_row():
    paths = app.openapi()["paths"]
    assert {(m.upper(), p) for p, ops in paths.items() for m in ops} == set(REQUESTS)
    assert set(EXPECTED) == set(REQUESTS)


@pytest.mark.parametrize(("method", "path"), sorted(REQUESTS, key=lambda k: (k[1], k[0])))
async def test_permission_matrix(client, world, method, path):
    headers, ids = world
    extra = REQUESTS[(method, path)]
    got = {}
    for actor in RUN_ORDER:
        r = await client.request(
            method,
            path.format(**ids),
            json=extra.get("json"),
            headers=headers[actor],
        )
        got[actor] = r.status_code
    want = dict(zip(ACTORS, EXPECTED[(method, path)], strict=True))
    assert {a: got[a] for a in ACTORS} == want
