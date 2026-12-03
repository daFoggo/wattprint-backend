import json
import uuid

import httpx
import pytest
from sqlalchemy import text

from account_service.database import SessionLocal
from account_service.services import demo
from account_service.settings import settings

pytestmark = pytest.mark.usefixtures("notification_erase")


@pytest.fixture
def keycloak(monkeypatch):
    """The realm's admin API: signs the service account in, records deletes, answers `status`."""
    monkeypatch.setattr(settings, "demo_admin_client_secret", "test-admin-secret")
    box = type("Box", (), {"deleted": [], "status": 204})()

    def handle(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            return httpx.Response(200, json={"access_token": "t"})
        box.deleted.append(request.url.path.rsplit("/", 1)[-1])
        return httpx.Response(box.status)

    monkeypatch.setattr(demo, "_transport", httpx.MockTransport(handle))
    return box


async def scalar(sql: str, **params):
    async with SessionLocal() as s:
        return await s.scalar(text(sql), params)


async def sub_of(user_id) -> str:
    return await scalar("SELECT keycloak_sub FROM public.tb_users WHERE id = :u", u=user_id)


async def test_member_leaves_and_the_home_stays(client, make_member, keycloak):
    owner = await make_member()
    member = await make_member("member", home_id=owner.home_id)
    sub = await sub_of(member.user_id)

    r = await client.delete("/api/v1/users/me", headers=member.headers)

    assert r.status_code == 204
    assert keycloak.deleted == [sub]
    assert await scalar("SELECT count(*) FROM public.tb_users WHERE id = :u", u=member.user_id) == 0
    assert await scalar("SELECT count(*) FROM public.tb_home WHERE id = :h", h=owner.home_id) == 1


async def test_owner_with_other_members_deletes_nothing(client, make_member, keycloak):
    owner = await make_member()
    member = await make_member("member", home_id=owner.home_id)

    r = await client.delete("/api/v1/users/me", headers=owner.headers)

    assert r.status_code == 409
    assert r.json()["code"] == "home_has_members"
    assert keycloak.deleted == []
    assert await scalar("SELECT count(*) FROM public.tb_users WHERE id = :u", u=owner.user_id) == 1
    assert await scalar("SELECT count(*) FROM public.tb_home WHERE id = :h", h=owner.home_id) == 1
    assert await scalar("SELECT count(*) FROM public.tb_users WHERE id = :u", u=member.user_id) == 1


async def test_without_the_admin_secret_nothing_is_erased(client, make_member, monkeypatch):
    monkeypatch.setattr(settings, "demo_admin_client_secret", "")
    owner = await make_member()

    r = await client.delete("/api/v1/users/me", headers=owner.headers)

    assert r.status_code == 503
    assert r.json()["code"] == "account_delete_unavailable"
    assert await scalar("SELECT count(*) FROM public.tb_users WHERE id = :u", u=owner.user_id) == 1
    assert await scalar("SELECT count(*) FROM public.tb_home WHERE id = :h", h=owner.home_id) == 1


async def test_a_new_account_without_a_home_can_delete_itself(client, make_token, keycloak):
    headers = {"Authorization": f"Bearer {make_token(sub=str(uuid.uuid4()))}"}

    assert (await client.delete("/api/v1/users/me", headers=headers)).status_code == 204
    assert len(keycloak.deleted) == 1


async def test_deleting_the_account_erases_its_notification_data(
    client, make_member, keycloak, notification_erase
):
    owner = await make_member()

    assert (await client.delete("/api/v1/users/me", headers=owner.headers)).status_code == 204

    (req,) = notification_erase.seen
    assert req.method == "POST" and req.url.path.endswith(f"/internal/users/{owner.user_id}/erase")
    assert req.headers["idempotency-key"].endswith(":notification")
    assert req.headers["x-service-key"] == "svc-key"


async def test_an_owner_who_cannot_leave_yet_loses_no_notification_data(
    client, make_member, keycloak, notification_erase
):
    owner = await make_member()
    await make_member("member", home_id=owner.home_id)

    assert (await client.delete("/api/v1/users/me", headers=owner.headers)).status_code == 409
    assert notification_erase.seen == []


async def test_a_sole_owner_has_the_home_erased_by_energy_before_the_account_goes(
    client, make_member, keycloak, energy
):
    owner = await make_member()

    r = await client.delete("/api/v1/users/me", headers=owner.headers)

    assert r.status_code == 204
    (req,) = [q for q in energy.seen if q.method == "POST"]
    assert req.url.path.endswith(f"/internal/energy/users/{owner.user_id}/erase")
    assert json.loads(req.content) == {"home_id": str(owner.home_id), "owner_alone": True}
    assert req.headers["x-service-key"] == "svc-key"
    assert len(keycloak.deleted) == 1
    assert await scalar("SELECT count(*) FROM public.tb_home WHERE id = :h", h=owner.home_id) == 0
    assert await scalar("SELECT count(*) FROM public.tb_users WHERE id = :u", u=owner.user_id) == 0


async def test_a_join_and_the_owners_delete_never_both_succeed(
    client, make_member, make_token, keycloak
):
    """The home's advisory lock orders them: the delete sees the new member (409) or the join sees
    the saga (404/409). Several rounds, because one interleaving proves nothing."""
    import asyncio
    import uuid

    outcomes = set()
    for _ in range(6):
        owner = await make_member()
        code = (await client.post("/api/v1/homes/current/invites", headers=owner.headers)).json()[
            "code"
        ]
        token = make_token(sub=str(uuid.uuid4()))
        joiner = {"Authorization": f"Bearer {token}"}
        assert (await client.get("/api/v1/users/me", headers=joiner)).status_code == 200

        gone, joined = await asyncio.gather(
            client.delete("/api/v1/users/me", headers=owner.headers),
            client.post("/api/v1/homes/invites/accept", json={"code": code}, headers=joiner),
        )

        deleted = gone.status_code in (202, 204)
        assert not (deleted and joined.status_code == 200), (gone.text, joined.text)
        assert deleted or gone.json()["code"] == "home_has_members"
        outcomes.add((gone.status_code, joined.status_code))
    assert outcomes  # a failure above names the pair that broke the rule
