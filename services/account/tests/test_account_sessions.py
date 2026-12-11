import uuid

from wattprint_common.demo import GUEST_DOMAIN


def _session(sid: str, *, start_ms: int, last_ms: int, ip: str = "1.2.3.4", clients=None) -> dict:
    return {
        "id": sid,
        "ipAddress": ip,
        "start": start_ms,
        "lastAccess": last_ms,
        "clients": clients or {"c1": "wattprint-web"},
    }


async def test_sessions_mark_the_current_one(client, make_token, kc_admin):
    token = make_token(sid="s1")
    headers = {"Authorization": f"Bearer {token}"}
    kc_admin.sessions = [
        _session("s1", start_ms=1_700_000_000_000, last_ms=1_700_000_100_000, ip="10.0.0.1"),
        _session(
            "s2",
            start_ms=1_700_000_050_000,
            last_ms=1_700_000_200_000,
            ip="10.0.0.2",
            clients={"c2": "wattprint-web", "c1": "wattprint-mobile"},
        ),
    ]

    r = await client.get("/api/v1/users/me/sessions", headers=headers)
    assert r.status_code == 200
    items = r.json()
    assert [s["id"] for s in items] == ["s2", "s1"]  # newest last_access first
    assert items[0]["current"] is False
    assert items[0]["clients"] == ["wattprint-mobile", "wattprint-web"]
    assert items[1]["current"] is True
    assert items[1]["started"].endswith("Z") or "+00:00" in items[1]["started"]


async def test_revoking_someone_elses_session_is_404(client, make_member, kc_admin):
    member = await make_member()
    kc_admin.sessions = [_session("s1", start_ms=1_700_000_000_000, last_ms=1_700_000_100_000)]

    r = await client.delete("/api/v1/users/me/sessions/other-user-sid", headers=member.headers)
    assert r.status_code == 404
    assert r.json()["code"] == "session_not_found"
    assert kc_admin.deleted_sessions == []
    assert not any(req.method == "DELETE" for req in kc_admin.calls)


async def test_revoke_own_session_succeeds(client, make_member, kc_admin):
    member = await make_member()
    kc_admin.sessions = [_session("s2", start_ms=1_700_000_000_000, last_ms=1_700_000_100_000)]

    r = await client.delete("/api/v1/users/me/sessions/s2", headers=member.headers)
    assert r.status_code == 204
    assert kc_admin.deleted_sessions == ["s2"]


async def test_sign_out_others_keeps_the_current_session(client, make_token, kc_admin):
    token = make_token(sid="s1")
    headers = {"Authorization": f"Bearer {token}"}
    kc_admin.sessions = [
        _session("s1", start_ms=1_700_000_000_000, last_ms=1_700_000_100_000),
        _session("s2", start_ms=1_700_000_000_000, last_ms=1_700_000_200_000),
        _session("s3", start_ms=1_700_000_000_000, last_ms=1_700_000_300_000),
    ]

    r = await client.post("/api/v1/users/me/sessions/sign-out-others", headers=headers)
    assert r.status_code == 204
    assert set(kc_admin.deleted_sessions) == {"s2", "s3"}
    assert "s1" not in kc_admin.deleted_sessions


async def test_guest_cannot_list_sessions(client, make_token, kc_admin):
    guest_email = f"guest-{uuid.uuid4().hex[:8]}@{GUEST_DOMAIN}"
    headers = {"Authorization": f"Bearer {make_token(email=guest_email)}"}
    r = await client.get("/api/v1/users/me/sessions", headers=headers)
    assert r.status_code == 403
    assert r.json()["code"] == "guest_account"
