import time
import uuid

from sqlalchemy import text
from wattprint_common.demo import GUEST_DOMAIN

from account_service.database import SessionLocal
from account_service.services import members


async def person(client, make_token):
    """A signed-in account with no home."""
    token = make_token(sub=str(uuid.uuid4()))
    headers = {"Authorization": f"Bearer {token}"}
    me = (await client.get("/api/v1/users/me", headers=headers)).json()
    return headers, me["id"]


async def invite(client, owner) -> str:
    r = await client.post("/api/v1/homes/current/invites", headers=owner.headers)
    assert r.status_code == 201, r.text
    return r.json()["code"]


async def accept(client, headers, code):
    return await client.post("/api/v1/homes/invites/accept", json={"code": code}, headers=headers)


async def row(user_id):
    async with SessionLocal() as s:
        return (
            await s.execute(
                text("SELECT home_id, role, detail FROM public.tb_home_member WHERE user_id = :u"),
                {"u": user_id},
            )
        ).one_or_none()


async def test_an_invited_person_joins_seeing_days_only_and_the_code_works_once(
    client, make_member, make_token
):
    # QA report: path P1 (happy path, rule 6), plus a used code sent again -> 404
    owner = await make_member("owner")
    code = await invite(client, owner)
    headers, user = await person(client, make_token)

    r = await accept(client, headers, f" {code.lower()} ")

    assert r.status_code == 200, r.text
    assert tuple(await row(user)) == (owner.home_id, "member", "daily")
    late, _ = await person(client, make_token)
    again = await accept(client, late, code)
    assert (again.status_code, again.json()["code"]) == (404, "invite_invalid")
    async with SessionLocal() as s:  # the code itself is not stored
        stored = await s.scalar(
            text("SELECT code_hash FROM public.tb_home_invite WHERE home_id = :h"),
            {"h": owner.home_id},
        )
    assert code not in stored


async def test_an_expired_or_wrong_code_is_refused_and_guessing_stops(
    client, make_member, make_token
):
    # QA report: TC-HD-05 / P6 (expired code, 404), then TC-HD-04 / P5 (10th try, 429)
    owner = await make_member("owner")
    code = await invite(client, owner)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("UPDATE public.tb_home_invite SET expires_at = now() WHERE home_id = :h"),
            {"h": owner.home_id},
        )
    headers, user = await person(client, make_token)
    assert (await accept(client, headers, code)).status_code == 404
    got = [(await accept(client, headers, "WRONGCODE2")).status_code for _ in range(10)]
    assert got == [404] * 9 + [429]  # the expired try counts: the 10th in the window is refused
    assert await row(user) is None


async def test_a_wrong_code_then_the_right_one_joins(client, make_member, make_token):
    # QA report: P7 (code of no home, skips the lock), then P3 (one recent try kept)
    owner = await make_member("owner")
    code = await invite(client, owner)
    headers, user = await person(client, make_token)

    wrong = await accept(client, headers, "KHONGCO123")  # no home has this code
    right = await accept(client, headers, code)  # one recent try in the window

    assert (wrong.status_code, wrong.json()["code"]) == (404, "invite_invalid")
    assert right.status_code == 200, right.text
    assert len(members._tries[uuid.UUID(user)]) == 2


async def test_tries_older_than_the_window_no_longer_count(client, make_member, make_token):
    # QA report: P4 (loop 4-5-6 drops all 10 stale tries)
    owner = await make_member("owner")
    code = await invite(client, owner)
    headers, user = await person(client, make_token)
    tries = members._tries[uuid.UUID(user)]
    tries.extend([time.monotonic() - members.TRY_WINDOW_S - 100] * members.TRIES)

    r = await accept(client, headers, code)

    assert r.status_code == 200, r.text  # ten stale tries would have been a 429
    assert len(tries) == 1


async def test_a_member_of_a_home_cannot_take_an_invite_but_a_demo_viewer_can(client, make_member):
    # QA report: TC-HD-01 / P9 (rule 5: 409, code stays unused), then rule 6 for a demo viewer
    owner, other = await make_member("owner"), await make_member("owner")
    code = await invite(client, owner)
    r = await accept(client, other.headers, code)
    assert (r.status_code, r.json()["code"]) == (409, "already_has_home")
    viewer = await make_member("viewer", home_id=other.home_id)
    assert (await accept(client, viewer.headers, code)).status_code == 200  # still unused
    assert tuple(await row(viewer.user_id)) == (owner.home_id, "member", "daily")


async def test_only_the_owner_invites_lists_emails_and_changes_members(client, make_member):
    owner = await make_member("owner")
    member = await make_member("member", home_id=owner.home_id)
    viewer = await make_member("viewer", home_id=owner.home_id)

    listed = (await client.get("/api/v1/homes/current/members", headers=owner.headers)).json()
    assert [m["role"] for m in listed] == ["owner", "member"]  # demo visitors are not members
    assert all(m["email"] for m in listed)
    seen = (await client.get("/api/v1/homes/current/members", headers=member.headers)).json()
    assert [m["email"] for m in seen] == [None, None]
    r = await client.get("/api/v1/homes/current/members", headers=viewer.headers)
    assert r.status_code == 403

    one = f"/api/v1/homes/current/members/{member.user_id}"
    for who in (member, viewer):
        assert (
            await client.post("/api/v1/homes/current/invites", headers=who.headers)
        ).status_code == 403
        r = await client.patch(one, json={"detail": "full"}, headers=who.headers)
        assert r.status_code == 403
        assert (await client.delete(one, headers=who.headers)).status_code == 403
    own = f"/api/v1/homes/current/members/{owner.user_id}"
    assert (await client.delete(own, headers=owner.headers)).status_code == 404
    r = await client.patch(own, json={"detail": "daily"}, headers=owner.headers)
    assert r.status_code == 404


async def test_a_demo_guest_cannot_join_a_household(client, make_member, make_token):
    # QA report: TC-HD-02 / P2 (rule 1: blocked before the code is looked at)
    owner = await make_member("owner")
    code = await invite(client, owner)
    sub = str(uuid.uuid4())
    token = make_token(sub=sub, email=f"guest-{sub[:12]}@{GUEST_DOMAIN}")
    r = await accept(client, {"Authorization": f"Bearer {token}"}, code)
    assert (r.status_code, r.json()["code"]) == (403, "guest_cannot_join"), r.text


async def test_expired_guests_are_swept_even_with_an_invite_on_them(make_member, keycloak):
    from account_service.services import demo

    owner = await make_member("owner")
    email = f"guest-{uuid.uuid4().hex[:12]}@{GUEST_DOMAIN}"
    async with SessionLocal() as s, s.begin():
        guest = await s.scalar(
            text(
                "INSERT INTO public.tb_users (id, email, created_at) VALUES "
                "(uuidv7(), :e, now() - interval '3 days') RETURNING id"
            ),
            {"e": email},
        )
        await s.execute(
            text(
                "INSERT INTO public.tb_guest_provision (username, user_id, state, expires_at) "
                "VALUES (:e, :u, 'ACTIVE', now() - interval '2 days')"
            ),
            {"e": email, "u": guest},
        )
        await s.execute(
            text(
                "INSERT INTO public.tb_home_invite (id, home_id, code_hash, expires_at, used_by) "
                "VALUES (uuidv7(), :h, :c, now(), :u)"
            ),
            {"h": owner.home_id, "c": uuid.uuid4().hex, "u": guest},
        )
    await demo.sweep_guests()  # no Keycloak account to delete: the lookup finds none
    async with SessionLocal() as s:
        sql = text("SELECT count(*) FROM public.tb_users WHERE id = :u")
        assert await s.scalar(sql, {"u": guest}) == 0


async def events() -> list[tuple[str, dict]]:
    async with SessionLocal() as s:
        rows = await s.execute(
            text(
                "SELECT routing_key, payload FROM public.tb_outbox "
                "WHERE routing_key LIKE 'account.member.%' ORDER BY created_at"
            )
        )
        return [(r.routing_key, r.payload) for r in rows]


async def test_removing_leaving_and_cutting_to_daily_emit_one_event_each(client, make_member):
    owner = await make_member("owner")
    removed = await make_member("member", home_id=owner.home_id)
    leaving = await make_member("member", home_id=owner.home_id)
    cut = await make_member("member", home_id=owner.home_id)
    before = len(await events())

    r = await client.delete(
        f"/api/v1/homes/current/members/{removed.user_id}", headers=owner.headers
    )
    assert r.status_code == 204, r.text
    r = await client.delete("/api/v1/homes/current/membership", headers=leaving.headers)
    assert r.status_code == 204, r.text
    one = f"/api/v1/homes/current/members/{cut.user_id}"
    for _ in range(2):  # the second cut changes nothing: no second event
        r = await client.patch(one, json={"detail": "daily"}, headers=owner.headers)
        assert r.status_code == 204, r.text

    new = (await events())[before:]
    assert [k for k, _ in new] == [
        "account.member.removed",
        "account.member.removed",
        "account.member.changed",
    ]
    assert [p["user_id"] for _, p in new] == [str(u.user_id) for u in (removed, leaving, cut)]
    assert new[2][1]["detail"] == "daily"
    for m in (removed, leaving):
        assert await row(m.user_id) is None
    r = await client.delete("/api/v1/homes/current/membership", headers=owner.headers)
    assert r.status_code == 403
