"""The deletion saga (docs/system/architecture/target.md, section 7.2): states, retries,
compensation."""

import base64
import json
import uuid

import httpx
import jwt
import pytest
from sqlalchemy import text

from account_service.database import SessionLocal
from account_service.services import account, clients, demo
from account_service.settings import settings

pytestmark = pytest.mark.usefixtures("notification_erase", "copilot_erase")


async def clear() -> None:
    async with SessionLocal() as s, s.begin():
        await s.execute(text("DELETE FROM public.tb_deletion_saga"))


@pytest.fixture(autouse=True)
async def quick(monkeypatch):
    monkeypatch.setattr(settings, "saga_wait_s", 0.4)
    monkeypatch.setattr(settings, "saga_stale_s", 0)
    monkeypatch.setattr(account, "POLL_S", 0.05)
    await clear()  # the sweep counts every open saga in the database: start and end clean
    yield
    await clear()


@pytest.fixture
def keycloak(monkeypatch):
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


async def saga_of(user_id) -> tuple:
    async with SessionLocal() as s:
        return (
            await s.execute(
                text("SELECT id, state FROM public.tb_deletion_saga WHERE user_id = :u"),
                {"u": user_id},
            )
        ).one()


async def sweep() -> int:
    async with SessionLocal() as s, s.begin():  # the backoff has passed
        await s.execute(text("UPDATE public.tb_deletion_saga SET next_at = now()"))
    clients._made.clear()  # and the breaker an outage opened
    return await account.sweep()


async def users(user_id) -> int:
    return await scalar("SELECT count(*) FROM public.tb_users WHERE id = :u", u=user_id)


async def invite(client, owner) -> str:
    r = await client.post("/api/v1/homes/current/invites", headers=owner.headers)
    assert r.status_code == 201, r.text
    return r.json()["code"]


async def accept(client, make_token, code):
    token = make_token(sub=str(uuid.uuid4()))
    return await client.post(
        "/api/v1/homes/invites/accept",
        json={"code": code},
        headers={"Authorization": f"Bearer {token}"},
    )


async def test_success_deletes_everything_and_calls_each_service_with_its_key(
    client, make_member, keycloak, energy, copilot_erase, notification_erase, step_up
):
    owner = await make_member()
    proof = await step_up(owner, "delete")

    r = await client.delete("/api/v1/users/me", headers={**owner.headers, **proof})

    assert r.status_code == 204
    saga_id, state = await saga_of(owner.user_id)
    assert state == "DONE"
    assert energy.keys == [f"{saga_id}:energy"]
    assert [q.headers["idempotency-key"] for q in copilot_erase.seen] == [f"{saga_id}:copilot"]
    assert [q.headers["idempotency-key"] for q in notification_erase.seen] == [
        f"{saga_id}:notification"
    ]
    assert len(keycloak.deleted) == 1
    for table in ("tb_users", "tb_home_member", "tb_consent"):
        col = "id" if table == "tb_users" else "user_id"
        sql = f"SELECT count(*) FROM public.{table} WHERE {col} = :u"
        assert await scalar(sql, u=owner.user_id) == 0
    assert await scalar("SELECT count(*) FROM public.tb_home WHERE id = :h", h=owner.home_id) == 0


async def test_keycloak_down_gives_202_and_the_sweeper_completes_it(
    client, make_member, keycloak, step_up
):
    owner = await make_member()
    keycloak.status = 500
    proof = await step_up(owner, "delete")

    r = await client.delete("/api/v1/users/me", headers={**owner.headers, **proof})

    assert r.status_code == 202
    saga_id, state = await saga_of(owner.user_id)
    assert r.json() == {"saga_id": str(saga_id)} and state == "NOTIFICATION_ERASED"
    assert await users(owner.user_id) == 1
    active = await scalar("SELECT is_active FROM public.tb_users WHERE id = :u", u=owner.user_id)
    assert active is False

    keycloak.status = 204
    assert await sweep() == 1
    assert (await saga_of(owner.user_id))[1] == "DONE"
    assert await users(owner.user_id) == 0


async def test_energy_refusing_compensates_and_reopens_the_invites(
    client, make_member, make_token, keycloak, energy, step_up
):
    owner = await make_member()
    code = await invite(client, owner)
    energy.status = 409
    proof = await step_up(owner, "delete")

    r = await client.delete("/api/v1/users/me", headers={**owner.headers, **proof})

    assert r.status_code == 503 and r.json()["code"] == "account_delete_unavailable"
    assert (await saga_of(owner.user_id))[1] == "COMPENSATED"
    active = await scalar("SELECT is_active FROM public.tb_users WHERE id = :u", u=owner.user_id)
    assert active is True
    assert keycloak.deleted == []
    assert (await accept(client, make_token, code)).status_code == 200  # the invite works again


async def test_energy_down_waits_and_completes_when_back(
    client, make_member, keycloak, energy, step_up
):
    owner = await make_member()
    energy.down = True
    proof = await step_up(owner, "delete")

    r = await client.delete("/api/v1/users/me", headers={**owner.headers, **proof})

    assert r.status_code == 202
    assert (await saga_of(owner.user_id))[1] == "REQUESTED"  # kept, not compensated
    assert await users(owner.user_id) == 1

    energy.down = False
    assert await sweep() == 1
    assert (await saga_of(owner.user_id))[1] == "DONE"


async def test_energy_still_running_is_asked_again_with_the_same_key_until_done(
    client, make_member, keycloak, energy, step_up
):
    owner = await make_member()
    energy.status = 202
    proof = await step_up(owner, "delete")

    assert (
        await client.delete("/api/v1/users/me", headers={**owner.headers, **proof})
    ).status_code == 202
    assert (await saga_of(owner.user_id))[1] == "REQUESTED"
    assert len(energy.keys) > 1 and len(set(energy.keys)) == 1

    energy.status = 200
    await sweep()
    assert (await saga_of(owner.user_id))[1] == "DONE"
    assert len(set(energy.keys)) == 1  # repeating a call is what makes it safe


async def test_accepting_an_invite_during_the_deletion_is_409_home_closing(
    client, make_member, make_token, keycloak, energy, step_up
):
    # QA report: P8 (rule 3, the home's deletion is still open)
    owner = await make_member()
    code = await invite(client, owner)
    energy.down = True
    proof = await step_up(owner, "delete")
    assert (
        await client.delete("/api/v1/users/me", headers={**owner.headers, **proof})
    ).status_code == 202

    r = await accept(client, make_token, code)

    assert r.status_code == 409 and r.json()["code"] == "home_closing"


async def test_a_closing_home_is_checked_before_the_joiners_own_home(
    client, make_member, keycloak, energy, step_up
):
    # QA report: TC-HD-03 (C3 and C5 both true: C3 wins)
    owner, other = await make_member(), await make_member()
    code = await invite(client, owner)
    energy.down = True
    proof = await step_up(owner, "delete")
    assert (
        await client.delete("/api/v1/users/me", headers={**owner.headers, **proof})
    ).status_code == 202

    r = await client.post(
        "/api/v1/homes/invites/accept", json={"code": code}, headers=other.headers
    )

    assert (r.status_code, r.json()["code"]) == (409, "home_closing")  # not already_has_home


async def test_a_second_delete_while_one_is_open_is_409(
    client, make_member, keycloak, energy, step_up
):
    owner = await make_member()
    energy.down = True
    proof1 = await step_up(owner, "delete")
    assert (
        await client.delete("/api/v1/users/me", headers={**owner.headers, **proof1})
    ).status_code == 202

    proof2 = await step_up(owner, "delete")
    r = await client.delete("/api/v1/users/me", headers={**owner.headers, **proof2})

    assert r.status_code == 409 and r.json()["code"] == "account_deleting"
    sql = "SELECT count(*) FROM public.tb_deletion_saga WHERE user_id = :u"
    assert await scalar(sql, u=owner.user_id) == 1


async def test_a_saga_another_worker_holds_is_left_alone(client, make_member, keycloak, step_up):
    owner = await make_member()
    keycloak.status = 500
    proof = await step_up(owner, "delete")
    await client.delete("/api/v1/users/me", headers={**owner.headers, **proof})
    saga_id, _ = await saga_of(owner.user_id)
    keycloak.status = 204

    async with SessionLocal() as s, s.begin():  # a worker holds the row
        await s.execute(
            text("SELECT 1 FROM public.tb_deletion_saga WHERE id = :i FOR UPDATE"), {"i": saga_id}
        )
        assert await account.run(saga_id, 0.2) == "NOTIFICATION_ERASED"
    assert keycloak.deleted == [] or len(keycloak.deleted) == 1  # only the failed first try


async def test_the_gateway_sees_a_deletion_in_progress_not_a_disabled_account(
    client, make_member, keycloak, energy, monkeypatch, step_up
):
    monkeypatch.setattr(settings, "internal_service_key", "svc-key")
    owner = await make_member()
    energy.down = True
    proof = await step_up(owner, "delete")
    assert (
        await client.delete("/api/v1/users/me", headers={**owner.headers, **proof})
    ).status_code == 202

    claims = jwt.decode(owner.token, options={"verify_signature": False})
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    r = await client.get(
        "/api/v1/internal/authz/api/v1/users/me",
        headers={"x-service-key": "svc-key", "x-jwt-payload": payload},
    )

    assert r.status_code == 409 and r.json()["code"] == "account_deleting"


async def test_deleting_a_homes_only_member_removes_its_invites(
    client, make_member, keycloak, energy, step_up
):
    """Once energy has its own database, no cascade from the home row removes them."""
    owner = await make_member()
    await invite(client, owner)
    energy.keep_home = True
    proof = await step_up(owner, "delete")

    assert (
        await client.delete("/api/v1/users/me", headers={**owner.headers, **proof})
    ).status_code == 204

    sql = "SELECT count(*) FROM public.tb_home_invite WHERE home_id = :h"
    assert await scalar(sql, h=owner.home_id) == 0
