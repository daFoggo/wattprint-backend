"""Guest demo accounts between account and Keycloak (docs/system/architecture/target.md, section
7.3)."""

import json
import uuid

import httpx
import pytest
from sqlalchemy import text

from account_service.database import SessionLocal
from account_service.services import demo

pytestmark = pytest.mark.usefixtures("notification_erase", "seeded", "no_guests")
HEADERS = {"X-Demo-Secret": "web-secret", "X-Demo-Visitor": "203.0.113.7"}
URL = "/api/v1/demo/homes/2/guest"


@pytest.fixture(autouse=True)
async def clean_outbox():
    sql = text("DELETE FROM public.tb_outbox WHERE routing_key = 'account.guest.expired'")
    async with SessionLocal() as s, s.begin():
        await s.execute(sql)
    yield
    async with SessionLocal() as s, s.begin():
        await s.execute(sql)


async def rows(sql="SELECT username, sub, state, attempts FROM public.tb_guest_provision"):
    async with SessionLocal() as s:
        return [dict(r._mapping) for r in (await s.execute(text(sql))).all()]


async def count(table: str) -> int:
    where = " WHERE email LIKE '%@guest.wattprint.local'" if table == "tb_users" else ""
    async with SessionLocal() as s:
        return await s.scalar(text(f"SELECT count(*) FROM public.{table}{where}"))  # noqa: S608


async def provision(
    username, state, *, sub=None, user_id=None, expires="now() + interval '1 hour'"
):
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_guest_provision (username, sub, user_id, state, expires_at) "
                f"VALUES (:n, :s, :u, :t, {expires})"  # noqa: S608
            ),
            {"n": username, "s": sub, "u": user_id, "t": state},
        )


async def events() -> list[dict]:
    sql = (
        "SELECT payload::text AS p FROM public.tb_outbox "
        "WHERE routing_key = 'account.guest.expired'"
    )
    return [json.loads(r["p"]) for r in await rows(sql)]


async def test_keycloak_down_at_create_leaves_no_row(client, keycloak):
    keycloak.down = True
    r = await client.post(URL, headers=HEADERS)
    assert (r.status_code, r.json()["code"]) == (503, "demo_unavailable")
    assert await rows() == []


async def test_a_lost_create_reply_is_undone_by_username(client, keycloak, monkeypatch):
    async def lost(self, email, password):  # Keycloak made it, the answer never came
        keycloak.created.append((str(uuid.uuid4()), email))
        raise httpx.ReadTimeout("slow")

    monkeypatch.setattr(demo._Keycloak, "create", lost)
    r = await client.post(URL, headers=HEADERS)
    assert (r.status_code, r.json()["code"]) == (503, "demo_unavailable")
    assert keycloak.deleted == [keycloak.created[0][0]]
    assert await rows() == []


async def test_a_failed_undo_makes_an_orphan_the_sweep_cleans(client, keycloak):
    keycloak.refuse_grant = True
    keycloak.delete_status = 500
    r = await client.post(URL, headers=HEADERS)
    assert (r.status_code, r.json()["code"]) == (503, "demo_unavailable")  # not the undo's error
    [orphan] = await rows()
    sub, email = keycloak.created[0]
    assert (orphan["state"], orphan["sub"], orphan["username"]) == ("ORPHAN", sub, email)

    assert await demo.sweep_guests() == 0  # Keycloak still refuses: kept, retried later
    [orphan] = await rows()
    assert (orphan["state"], orphan["attempts"]) == ("ORPHAN", 1)

    keycloak.delete_status = 204
    async with SessionLocal() as s, s.begin():
        await s.execute(text("UPDATE public.tb_guest_provision SET next_at = now()"))
    assert await demo.sweep_guests() == 1
    assert (await rows(), keycloak.deleted) == ([], [sub])


async def test_an_undo_that_raises_does_not_replace_the_original_error(
    client, keycloak, monkeypatch
):
    async def down(self, sub):
        raise httpx.ConnectError("down")

    keycloak.refuse_grant = True
    monkeypatch.setattr(demo._Keycloak, "delete", down)
    r = await client.post(URL, headers=HEADERS)
    assert (r.status_code, r.json()["code"]) == (503, "demo_unavailable")
    assert [o["state"] for o in await rows()] == ["ORPHAN"]


async def test_an_orphan_without_sub_is_found_by_username(client, keycloak):
    sub = str(uuid.uuid4())
    keycloak.created.append((sub, "guest-lost@guest.wattprint.local"))
    await provision("guest-lost@guest.wattprint.local", "ORPHAN")
    assert await demo.sweep_guests() == 1
    assert (await rows(), keycloak.deleted) == ([], [sub])


async def test_orphan_cleanup_treats_404_as_success(client, keycloak):
    keycloak.delete_status = 404
    await provision("guest-gone@guest.wattprint.local", "ORPHAN", sub=str(uuid.uuid4()))
    assert await demo.sweep_guests() == 1
    assert await rows() == []


async def test_an_expired_guest_is_deleted_with_one_event(client, keycloak):
    assert (await client.post(URL, headers=HEADERS)).status_code == 200
    [guest] = await rows()
    assert guest["state"] == "ACTIVE"
    sub = keycloak.created[0][0]
    assert await count("tb_users") == 1

    assert await demo.sweep_guests() == 0  # still a day to go
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("UPDATE public.tb_guest_provision SET expires_at = now() - interval '1 minute'")
        )
        user_id = await s.scalar(text("SELECT user_id FROM public.tb_guest_provision"))
    keycloak.delete_status = 500  # first Keycloak refuses: EXPIRING, event already out
    assert await demo.sweep_guests() == 0
    [guest] = await rows()
    assert (guest["state"], guest["attempts"]) == ("EXPIRING", 1)
    assert [e["user_id"] for e in await events()] == [str(user_id)]

    keycloak.delete_status = 204
    async with SessionLocal() as s, s.begin():
        await s.execute(text("UPDATE public.tb_guest_provision SET next_at = now()"))
    assert await demo.sweep_guests() == 1
    assert await demo.sweep_guests() == 0
    assert (await rows(), await count("tb_users"), keycloak.deleted) == ([], 0, [sub])
    assert len(await events()) == 1


@pytest.mark.parametrize("state", ["PROVISIONING", "ACTIVE"])
async def test_the_guest_cap_counts_open_provisions(client, keycloak, monkeypatch, state):
    monkeypatch.setattr(demo, "GUESTS_MAX", 1)
    await provision("guest-held@guest.wattprint.local", state)
    r = await client.post(URL, headers=HEADERS)
    assert (r.status_code, r.json()["code"]) == (503, "demo_full")
    assert keycloak.created == []
    await provision("guest-orphan@guest.wattprint.local", "ORPHAN")  # not counted
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("DELETE FROM public.tb_guest_provision WHERE state = :t"), {"t": state}
        )
    assert (await client.post(URL, headers=HEADERS)).status_code == 200
