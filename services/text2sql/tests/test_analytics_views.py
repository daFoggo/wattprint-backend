import json
import os
import unittest
import uuid
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import create_async_engine

from text2sql_service.database import async_url

URL = os.environ.get("ANALYTICS_TEST_DATABASE_URL")
CONTRACT = json.loads(
    (Path(__file__).parents[3] / "tests" / "contract" / "analytics_contract.json").read_text(
        "utf-8"
    )
)


@unittest.skipUnless(
    URL, "Đặt ANALYTICS_TEST_DATABASE_URL trỏ tới database tạm đã chạy alembic upgrade head."
)
class AnalyticsViewTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.engine = create_async_engine(async_url(URL))
        self.connection = await self.engine.connect()
        self.transaction = await self.connection.begin()
        self.addAsyncCleanup(self.engine.dispose)
        self.addAsyncCleanup(self.connection.close)
        self.addAsyncCleanup(self.transaction.rollback)
        self.home, self.other = uuid.uuid4(), uuid.uuid4()
        for home in (self.home, self.other):
            for table in ("reading_1h", "reading_1d"):
                await self.run_sql(
                    f"INSERT INTO analytics.{table} (bucket, series_id, home_id, last_w) VALUES "
                    "(now(), :s, :h, 7)",
                    s=uuid.uuid4(),
                    h=home,
                )
            await self.run_sql(
                "INSERT INTO analytics.tb_alert (id, home_id, kind, ts, payload) "
                "VALUES (:i, :h, 'k', "
                '\'2026-12-01 10:30+07\', \'{"start": 1, "at": 2, "value": 3, "signal": '
                '"odd_hour"}\')',
                i=uuid.uuid4(),
                h=home,
            )

    async def run_sql(self, sql: str, **params):
        return await self.connection.execute(text(sql), params)

    async def as_reader(self, detail: str | None) -> None:
        token = uuid.uuid4()
        if detail:
            await self.run_sql(
                "INSERT INTO analytics.tb_scope_token (token, home_id, detail) VALUES (:t, :h, :d)",
                t=token,
                h=self.home,
                d=detail,
            )
        await self.run_sql("SET LOCAL ROLE analytics_ro")
        await self.run_sql(
            "SELECT set_config('app.copilot_token', :t, true)", t=str(token) if detail else "x"
        )

    async def count(self, view: str) -> int:
        return (await self.run_sql(f"SELECT count(*) FROM copilot_ro.{view}")).scalar()

    async def test_views_have_the_contract_columns(self) -> None:
        rows = await self.run_sql(
            "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = "
            "'copilot_ro'"
        )
        views: dict[str, set[str]] = {}
        for table, column in rows:
            views.setdefault(table, set()).add(column)
        self.assertEqual(views, {name: set(columns) for name, columns in CONTRACT.items()})

    async def test_no_token_sees_nothing(self) -> None:
        await self.as_reader(None)
        self.assertEqual(
            [await self.count(v) for v in ("reading_1d", "reading_1h", "alert")], [0, 0, 0]
        )

    async def test_daily_sees_one_home_and_no_hours(self) -> None:
        await self.as_reader("daily")
        self.assertEqual(await self.count("reading_1d"), 1)
        self.assertEqual(await self.count("reading_1h"), 0)
        ts, payload = (await self.run_sql("SELECT ts, payload FROM copilot_ro.alert")).one()
        self.assertEqual(payload, {"signal": "odd_hour"})
        self.assertEqual(ts.timestamp() % 86400, 17 * 3600)

    async def test_hourly_sees_hours_of_its_home_only(self) -> None:
        await self.as_reader("hourly")
        self.assertEqual(await self.count("reading_1h"), 1)
        self.assertEqual(
            (await self.run_sql("SELECT payload FROM copilot_ro.alert")).scalar()["start"], 1
        )

    async def test_a_daily_reader_sees_no_last_power_of_the_day(self) -> None:
        for table in ("device_estimate_1d",):
            await self.run_sql(
                f"INSERT INTO analytics.{table} (bucket, series_id, home_id, last_w) VALUES "
                "(now(), :s, :h, 7)",
                s=uuid.uuid4(),
                h=self.home,
            )
        for detail, seen in (("daily", None), ("hourly", 7)):
            with self.subTest(detail):
                nested = await self.connection.begin_nested()
                await self.as_reader(detail)
                for view in ("reading_1d", "device_estimate_1d"):
                    self.assertEqual(
                        (await self.run_sql(f"SELECT last_w FROM copilot_ro.{view}")).scalar(), seen
                    )
                await nested.rollback()

    async def test_reader_cannot_reach_the_base_tables(self) -> None:
        for table in (
            "analytics.reading_1d",
            "analytics.tb_scope_token",
            "public.tb_database_connections",
        ):
            with self.subTest(table=table), self.assertRaises(ProgrammingError):
                nested = await self.connection.begin_nested()
                try:
                    await self.run_sql("SET LOCAL ROLE analytics_ro")
                    await self.run_sql(f"SELECT 1 FROM {table}")
                finally:
                    await nested.rollback()
