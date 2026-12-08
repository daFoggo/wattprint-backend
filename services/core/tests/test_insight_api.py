from sqlalchemy import text

from app.database import SessionLocal


async def test_cohort_is_404_until_a_cohort_is_stored(client, make_member):
    me = await make_member("member", home_type="house")
    r = await client.get("/api/v1/insights/cohort", headers=me.headers)
    assert (r.status_code, r.json()["code"]) == (404, "cohort_too_small")

    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO public.tb_cohort_stat VALUES "
                "('all', '2026-11-09', 100, 200, 300, 400, 12)"
            )
        )
    try:
        r = await client.get("/api/v1/insights/cohort", headers=me.headers)
        assert r.status_code == 200
        body = r.json()
        assert (body["cohort_key"], body["homes"], body["p10"], body["kwh"]) == (
            "all",
            12,
            72.0,
            None,  # 100 W over 30 days; this home has no readings
        )
    finally:
        async with SessionLocal() as s, s.begin():
            await s.execute(text("DELETE FROM public.tb_cohort_stat WHERE cohort_key = 'all'"))


async def _alert(home_id, kind="unexplained_load", ts="now()", **cols):
    async with SessionLocal() as s, s.begin():
        return await s.scalar(
            text(
                "INSERT INTO public.tb_alert "
                "(home_id, kind, severity, ts, payload, dedup_key, status) "
                f"VALUES (:h, :k, :sev, {ts}, :p, :d, :st) RETURNING id"
            ),
            {
                "h": home_id,
                "k": kind,
                "d": cols.get("dedup", kind),
                "sev": cols.get("severity", "warning"),
                "p": '{"watts": 900, "usual_w": 200, "minutes": 45}',
                "st": cols.get("status", "open"),
            },
        )


async def test_alerts_paginate_with_offset_and_total_header(client, make_member):
    me = await make_member("member")
    ids = [
        await _alert(me.home_id, ts=f"now() - interval '{i} hours'", dedup=f"d{i}")
        for i in range(5)
    ]
    other = await make_member("owner")
    await _alert(other.home_id)

    url = "/api/v1/insights/alerts"
    p1 = await client.get(f"{url}?limit=2", headers=me.headers)
    p2 = await client.get(f"{url}?limit=2&offset=2", headers=me.headers)
    p3 = await client.get(f"{url}?limit=2&offset=4", headers=me.headers)
    assert [a["id"] for a in p1.json() + p2.json() + p3.json()] == [str(i) for i in ids]
    assert {p.headers["x-total-count"] for p in (p1, p2, p3)} == {"5"}
    assert len(p3.json()) == 1
    r = await client.get(f"{url}?status=resolved", headers=me.headers)
    assert (r.json(), r.headers["x-total-count"]) == ([], "0")
    assert (await client.get(f"{url}?limit=101", headers=me.headers)).status_code == 422
    assert (await client.get(f"{url}?offset=-1", headers=me.headers)).status_code == 422
    assert len((await client.get(f"{url}?limit=100", headers=me.headers)).json()) == 5


async def test_alerts_list_and_acknowledge_stay_inside_the_home(client, make_member):
    me = await make_member("member")
    other = await make_member("owner")
    mine = await _alert(me.home_id)
    old = await _alert(me.home_id, "standby_high", "now() - interval '2 days'", status="resolved")
    theirs = await _alert(other.home_id)

    r = await client.get("/api/v1/insights/alerts", headers=me.headers)
    assert r.status_code == 200
    assert [a["id"] for a in r.json()] == [str(mine), str(old)]
    assert r.json()[0]["payload"] == {"watts": 900, "usual_w": 200, "minutes": 45}
    assert r.json()[0]["device"] is None

    url = f"/api/v1/insights/alerts/{mine}"
    assert (
        await client.patch(url, json={"status": "resolved"}, headers=me.headers)
    ).status_code == 422
    assert (
        await client.patch(url, json={"status": "acknowledged"}, headers=me.headers)
    ).status_code == 204
    r = await client.get("/api/v1/insights/alerts?status=acknowledged", headers=me.headers)
    assert [a["id"] for a in r.json()] == [str(mine)]
    r = await client.patch(
        f"/api/v1/insights/alerts/{theirs}", json={"status": "acknowledged"}, headers=me.headers
    )
    assert (r.status_code, r.json()["code"]) == (404, "alert_not_found")
