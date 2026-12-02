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
                f"VALUES (:h, :k, :sev, {ts}, :p, :k, :st) RETURNING id"
            ),
            {
                "h": home_id,
                "k": kind,
                "sev": cols.get("severity", "warning"),
                "p": '{"watts": 900, "usual_w": 200, "minutes": 45}',
                "st": cols.get("status", "open"),
            },
        )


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
