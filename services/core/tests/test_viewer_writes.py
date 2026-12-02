import uuid

import pytest

WRITES = [
    ("PATCH", "/api/v1/homes/current", {"name": "Mine now"}),
    ("PATCH", f"/api/v1/insights/alerts/{uuid.uuid4()}", {"seen": True}),
    ("POST", f"/api/v1/insights/alerts/{uuid.uuid4()}/feedback", {"verdict": "useful"}),
    ("POST", "/api/v1/insights/watches", {}),
    ("DELETE", f"/api/v1/insights/watches/{uuid.uuid4()}", None),
]


@pytest.mark.parametrize(("method", "path", "body"), WRITES)
async def test_a_viewer_cannot_change_the_home(client, make_member, method, path, body):
    owner = await make_member("owner")
    viewer = await make_member("viewer", home_id=owner.home_id)
    r = await client.request(method, path, headers=viewer.headers, json=body)
    assert r.status_code == 403, r.text
    assert r.json()["code"] == "home_read_only"


@pytest.mark.parametrize(("method", "path", "body"), WRITES[1:])
async def test_a_member_still_can(client, make_member, method, path, body):
    member = await make_member(role="member")
    r = await client.request(method, path, headers=member.headers, json=body)
    assert r.status_code != 403 or r.json().get("code") != "home_read_only"


async def test_a_viewer_lists_no_watch_of_the_demo_home(client, make_member):
    # Watches are their setter's: a viewer's list is empty, so the web shows it no cancel button.
    owner = await make_member("owner")
    visitor = (await make_member("viewer", home_id=owner.home_id)).headers
    body = {"metric": "power_w", "op": "gt", "threshold": 100000, "label": "Công suất"}
    r = await client.post("/api/v1/insights/watches", headers=owner.headers, json=body)
    assert r.status_code == 201, r.text
    r = await client.get("/api/v1/insights/watches", headers=visitor)
    assert r.status_code == 200 and r.json() == []
    assert len((await client.get("/api/v1/insights/watches", headers=owner.headers)).json()) == 1


async def test_a_viewer_keeps_its_own_settings_and_chats(client, make_member):
    owner = await make_member("owner")
    visitor = (await make_member("viewer", home_id=owner.home_id)).headers
    assert (await client.get("/api/v1/copilot/conversations", headers=visitor)).status_code == 200
