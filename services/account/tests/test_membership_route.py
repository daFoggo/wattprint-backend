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
