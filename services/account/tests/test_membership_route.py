import uuid

SVC = {"x-service-key": "svc-key"}


async def test_the_membership_route_answers_role_and_detail_or_404(client, make_member):
    owner = await make_member("owner")
    url = f"/api/v1/internal/users/{owner.user_id}/membership"
    r = await client.get(url, params={"home_id": str(owner.home_id)}, headers=SVC)
    assert r.json()["role"] == "owner" and r.json()["home_id"] == str(owner.home_id)
    r = await client.get(url, params={"home_id": str(uuid.uuid4())}, headers=SVC)
    assert r.status_code == 404
    assert (await client.get(url)).status_code == 403  # no service key


async def test_the_membership_route_says_whether_wappi_is_consented(
    client, make_member, monkeypatch
):
    from account_service.settings import settings

    monkeypatch.setattr(settings, "consent_enforced", True)
    yes = await make_member("owner", consent=("wappi",))
    no = await make_member("member", home_id=yes.home_id, consent=("email",))
    for m, want in ((yes, True), (no, False)):
        url = f"/api/v1/internal/users/{m.user_id}/membership"
        r = await client.get(url, params={"home_id": str(m.home_id)}, headers=SVC)
        assert r.json()["wappi_consent"] is want
