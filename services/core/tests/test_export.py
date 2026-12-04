"""The text2sql export (target.md 7.5): its own key, the copilot_ro columns plus home_id, pages
keyed by (bucket, series_id), and the erase marks."""

import json
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import text
from test_erase_history import OLD, seed

from app.config import settings
from app.database import SessionLocal
from app.modules.tools.routes.export import TABLES, _series_sql

CONTRACT_FILE = Path(__file__).parents[3] / "tests" / "contract" / "analytics_contract.json"
CONTRACT = json.loads(CONTRACT_FILE.read_text("utf-8"))
KEY = {"x-service-key": "t2s-key"}
URL = "/api/v1/internal/export/{}"


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setattr(settings, "text2sql_export_key", "t2s-key")


async def test_only_text2sqls_key_reads_the_export(client, monkeypatch):
    assert (await client.get(URL.format("home"))).status_code == 401
    wrong = {"x-service-key": "svc-key"}
    assert (await client.get(URL.format("home"), headers=wrong)).status_code == 401
    monkeypatch.setattr(settings, "text2sql_service_key", "claim-key")
    claim = {"x-service-key": "claim-key"}  # the claim key no longer opens the export
    assert (await client.get(URL.format("home"), headers=claim)).status_code == 401
    monkeypatch.setattr(settings, "text2sql_export_key", "")
    empty = {"x-service-key": ""}
    assert (await client.get(URL.format("home"), headers=empty)).status_code == 401
    monkeypatch.setattr(settings, "text2sql_export_key", "t2s-key")
    assert (await client.get(URL.format("tb_users"), headers=KEY)).status_code == 404


async def test_the_contract_is_the_copilot_ro_views(client):
    async with SessionLocal() as s:
        rows = await s.execute(
            text(
                "SELECT table_name, column_name FROM information_schema.columns "
                "WHERE table_schema = 'copilot_ro'"
            )
        )
        views: dict = {}
        for table, column in rows:
            views.setdefault(table, set()).add(column)
    assert views == {name: set(cols) for name, cols in CONTRACT.items()}


async def test_rows_carry_the_contract_columns_and_pages_do_not_repeat(client, make_member):
    owner = await make_member()
    sid = await seed(owner.home_id)
    for name, columns in CONTRACT.items():
        r = await client.get(URL.format(name), headers=KEY, params={"limit": 20000})
        assert r.status_code == 200, name
        # The query's own columns: a dataset with no rows is still checked.
        sql = TABLES.get(name) or _series_sql(name, False, False)
        async with SessionLocal() as s:
            keys = (await s.execute(text(f"SELECT * FROM ({sql}) q LIMIT 0"), {"limit": 1})).keys()
        assert set(keys) == set(columns) | {"home_id"}, name
    mine = [
        a
        for a in (await client.get(URL.format("alert"), headers=KEY)).json()
        if a["home_id"] == str(owner.home_id)
    ]
    assert len(mine) == 2

    seen, after = [], {}
    while True:
        page = (
            await client.get(URL.format("reading_1h"), headers=KEY, params={"limit": 1, **after})
        ).json()
        if not page:
            break
        seen.append((page[0]["bucket"], page[0]["series_id"]))
        after = {"after_bucket": page[0]["bucket"], "after_series": page[0]["series_id"]}
    assert len(seen) == len(set(seen)) and sum(s == str(sid) for _, s in seen) == 2

    since = {"since": (OLD.replace(hour=12)).isoformat(), "limit": 20000}
    newer = (await client.get(URL.format("reading_1h"), headers=KEY, params=since)).json()
    assert sum(r["series_id"] == str(sid) for r in newer) == 1


async def test_a_history_erase_is_exported(client, make_member):
    owner = await make_member()
    r = await client.delete("/api/v1/homes/current/history", headers=owner.headers)
    assert r.status_code in (200, 204), r.text
    marks = (await client.get(URL.format("erased"), headers=KEY)).json()
    mine = [m for m in marks if m["home_id"] == str(owner.home_id)]
    assert len(mine) == 1 and datetime.fromisoformat(mine[0]["before"])
