import uuid

import pytest
from sqlalchemy import text

from account_service.database import SessionLocal
from account_service.settings import settings

KEY = {"X-Service-Key": "svc-key"}


async def test_recipients_lists_every_member_with_consent_and_activity(
    client, make_member, monkeypatch
):
    monkeypatch.setattr(settings, "consent_enforced", True)
    owner = await make_member("owner", consent=("email",))
    viewer = await make_member("viewer", home_id=owner.home_id, consent=())
    withdrew = await make_member("member", home_id=owner.home_id, consent=("email",))
    await _grant(withdrew.user_id, granted=False)
    r = await client.get(f"/api/v1/internal/homes/{owner.home_id}/recipients", headers=KEY)
    assert r.status_code == 200
    got = {m["user_id"]: m for m in r.json()["members"]}
    assert set(got) == {str(m.user_id) for m in (owner, viewer, withdrew)}
    assert set(got[str(owner.user_id)]) == {
        "user_id", "email", "role", "detail", "email_consent", "active"
    }  # fmt: skip
    assert got[str(owner.user_id)]["role"] == "owner"
    assert got[str(owner.user_id)]["email_consent"] is True
    assert got[str(owner.user_id)]["active"] is True
    assert got[str(viewer.user_id)]["email_consent"] is False
    assert got[str(withdrew.user_id)]["email_consent"] is False


async def test_recipients_of_an_unknown_home_is_empty(client):
    r = await client.get(f"/api/v1/internal/homes/{uuid.uuid4()}/recipients", headers=KEY)
    assert (r.status_code, r.json()) == (200, {"members": []})


async def test_an_old_consent_version_is_not_consent(client, make_member, monkeypatch):
    monkeypatch.setattr(settings, "consent_enforced", True)
    me = await make_member("owner", consent=())
    await _grant(me.user_id, version="1999-01-01")
    r = await client.get(f"/api/v1/internal/users/{me.user_id}/recipient", headers=KEY)
    assert r.json()["email_consent"] is False


async def test_recipient_has_the_home_and_404s_for_an_unknown_user(
    client, make_member, monkeypatch
):
    monkeypatch.setattr(settings, "consent_enforced", True)
    me = await make_member("owner", consent=("email",), name="Nhà Lan")
    r = await client.get(f"/api/v1/internal/users/{me.user_id}/recipient", headers=KEY)
    body = r.json()
    assert r.status_code == 200
    assert body["user_id"] == str(me.user_id) and body["email"]
    assert (body["active"], body["role"], body["email_consent"]) == (True, "owner", True)
    assert body["detail"] == "full"
    assert (body["home_id"], body["home_name"]) == (str(me.home_id), "Nhà Lan")
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("DELETE FROM public.tb_home_member WHERE user_id = :u"), {"u": me.user_id}
        )
    body = (await client.get(f"/api/v1/internal/users/{me.user_id}/recipient", headers=KEY)).json()
    assert (body["role"], body["home_id"], body["home_name"]) == (None, None, None)
    r = await client.get(f"/api/v1/internal/users/{uuid.uuid4()}/recipient", headers=KEY)
    assert r.status_code == 404


async def _grant(user_id, granted=True, version=None):
    from wattprint_common.outbound import CONSENT_VERSION

    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_consent (user_id, purpose, granted, version) "
                "VALUES (:u, 'email', :g, :v)"
            ),
            {"u": user_id, "g": granted, "v": version or CONSENT_VERSION},
        )


@pytest.mark.parametrize("path", ["/homes/{h}/recipients", "/users/{u}/recipient"])
async def test_internal_routes_refuse_without_the_service_key(client, path):
    path = path.format(h=uuid.uuid4(), u=uuid.uuid4())
    for headers in ({}, {"X-Service-Key": "wrong"}):
        r = await client.get(f"/api/v1/internal{path}", headers=headers)
        assert (r.status_code, r.json()["code"]) == (403, "service_key_invalid")
