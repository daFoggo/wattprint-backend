import json
import uuid

import pytest
from sqlalchemy import text

from account_service.database import SessionLocal

pytestmark = pytest.mark.usefixtures("notification_erase")


async def home_of(client, headers):
    """(home id, role) of the signed-in account's membership row."""
    uid = (await client.get("/api/v1/users/me", headers=headers)).json()["id"]
    async with SessionLocal() as s:
        r = (
            await s.execute(
                text("SELECT home_id, role FROM public.tb_home_member WHERE user_id = :u"),
                {"u": uid},
            )
        ).first()
    return (r.home_id, r.role) if r else None


@pytest.fixture
async def visitor(client, make_token):
    """A signed-in account that belongs to no home (a new sign-up); its row is removed after."""
    from account_service.database import SessionLocal

    headers = {"Authorization": f"Bearer {make_token(sub=str(uuid.uuid4()))}"}
    me = (await client.get("/api/v1/users/me", headers=headers)).json()
    yield headers
    async with SessionLocal() as s, s.begin():
        await s.execute(text("DELETE FROM public.tb_users WHERE id = :u"), {"u": me["id"]})


async def test_homes_lists_only_seeded(client, seeded):
    r = await client.get("/api/v1/demo/homes")
    assert r.status_code == 200
    assert r.json() == [
        {
            "key": "2",
            "house": 2,
            "name": "REFIT House 2",
            "devices": [
                {"label": "Fridge", "name": "Fridge-Freezer"},
                {"label": "Kettle", "name": "Kettle"},
            ],
        },
        {
            "key": "3",
            "house": 3,
            "name": "REFIT House 3",
            "devices": [{"label": "Kettle", "name": "Kettle"}],
        },
    ]
    assert "@" not in r.text


async def test_a_visitor_views_a_demo_home_read_only_and_can_switch(client, seeded, visitor):
    r = await client.post("/api/v1/demo/homes/2/view", headers=visitor)
    assert r.status_code == 200
    assert r.json()["id"] == str(seeded[0].home_id)
    assert r.json()["role"] == "viewer"
    assert await home_of(client, visitor) == (seeded[0].home_id, "viewer")
    # Again on the same home: nothing changes; on another: the one viewer row moves there.
    assert (await client.post("/api/v1/demo/homes/2/view", headers=visitor)).status_code == 200
    r = await client.post("/api/v1/demo/homes/3/view", headers=visitor)
    assert r.json()["id"] == str(seeded[1].home_id)
    assert (await home_of(client, visitor))[0] == seeded[1].home_id


async def test_two_tabs_viewing_at_once_both_succeed(client, seeded, visitor):
    import asyncio

    rs = await asyncio.gather(
        client.post("/api/v1/demo/homes/2/view", headers=visitor),
        client.post("/api/v1/demo/homes/3/view", headers=visitor),
    )
    assert [r.status_code for r in rs] == [200, 200]
    assert (await home_of(client, visitor))[1] == "viewer"


@pytest.mark.parametrize("key", ["5-heat", "9", "2;drop"])
async def test_view_unknown_or_unseeded_404(client, seeded, visitor, key):
    r = await client.post(f"/api/v1/demo/homes/{key}/view", headers=visitor)
    assert r.status_code == 404


async def test_a_member_of_a_real_home_is_not_made_a_viewer(client, seeded, make_member):
    member = await make_member(role="member")
    r = await client.post("/api/v1/demo/homes/2/view", headers=member.headers)
    assert r.status_code == 409
    assert r.json()["code"] == "demo_not_for_members"
    assert await home_of(client, member.headers) == (member.home_id, "member")


async def test_viewing_needs_a_token(client, seeded):
    assert (await client.post("/api/v1/demo/homes/2/view")).status_code == 401


async def test_the_password_grant_is_gone(client, seeded):
    r = await client.post("/api/v1/demo/session", json={"house": "2"})
    assert r.status_code in (404, 405)


# --- Guest accounts: one click from the sign-in page into a demo home (POST .../guest) ---

GUEST_HEADERS = {"X-Demo-Secret": "web-secret", "X-Demo-Visitor": "203.0.113.7"}


async def test_a_guest_is_made_and_signed_in_as_a_viewer_of_the_home(
    client, seeded, keycloak, no_guests
):
    r = await client.post("/api/v1/demo/homes/2/guest", headers=GUEST_HEADERS)
    assert r.status_code == 200, r.text
    tokens = r.json()
    assert set(tokens) == {
        "access_token",
        "refresh_token",
        "id_token",
        "expires_in",
        "refresh_expires_in",
    }
    [(sub, email)] = keycloak.created
    assert email.endswith("@guest.wattprint.local")
    created = json.loads(next(c for c in keycloak.calls if c.url.path.endswith("/users")).content)
    password = created["credentials"][0]["value"]
    assert password not in r.text
    assert created["emailVerified"] is True
    me = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert await home_of(client, me) == (seeded[0].home_id, "viewer")
    assert keycloak.deleted == []


@pytest.mark.parametrize("headers", [{}, {"X-Demo-Secret": "wrong"}])
async def test_a_guest_needs_the_dashboard_secret(client, seeded, keycloak, headers):
    r = await client.post("/api/v1/demo/homes/2/guest", headers=headers)
    assert r.status_code == 403
    assert keycloak.calls == []


async def test_a_guest_for_an_unknown_home_404(client, seeded, keycloak):
    r = await client.post("/api/v1/demo/homes/9/guest", headers=GUEST_HEADERS)
    assert r.status_code == 404
    assert keycloak.created == []


async def test_a_refused_grant_deletes_the_new_account(client, seeded, keycloak, no_guests):
    keycloak.refuse_grant = True
    r = await client.post("/api/v1/demo/homes/2/guest", headers=GUEST_HEADERS)
    assert r.status_code == 503
    assert keycloak.deleted == [keycloak.created[0][0]]


async def test_guests_are_capped(client, seeded, keycloak, no_guests, monkeypatch):
    from account_service.services import demo

    monkeypatch.setattr(demo, "GUESTS_MAX", 0)
    r = await client.post("/api/v1/demo/homes/2/guest", headers=GUEST_HEADERS)
    assert (r.status_code, r.json()["code"]) == (503, "demo_full")
    assert keycloak.created == []


async def test_guests_are_rate_limited_per_visitor(
    client, seeded, keycloak, no_guests, monkeypatch
):
    from account_service.services import demo

    monkeypatch.setattr(demo, "GUESTS_PER_VISITOR", 1)
    r = await client.post("/api/v1/demo/homes/2/guest", headers=GUEST_HEADERS)
    assert r.status_code == 200
    r = await client.post("/api/v1/demo/homes/2/guest", headers=GUEST_HEADERS)
    assert r.status_code == 429
    other = {**GUEST_HEADERS, "X-Demo-Visitor": "198.51.100.9"}
    assert (await client.post("/api/v1/demo/homes/2/guest", headers=other)).status_code == 200


async def test_a_refused_token_check_answers_503_and_deletes_the_account(
    client, seeded, keycloak, no_guests, monkeypatch
):
    import jwt

    from account_service.services import demo

    def refuse(_token):
        raise jwt.InvalidIssuerError("issuer drift")

    monkeypatch.setattr(demo, "decode_access_token", refuse)
    r = await client.post("/api/v1/demo/homes/2/guest", headers=GUEST_HEADERS)
    assert (r.status_code, r.json()["code"]) == (503, "demo_unavailable")
    assert keycloak.deleted == [keycloak.created[0][0]]
