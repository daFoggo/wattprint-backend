import json
import os
import unittest
import uuid
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

URL = os.environ.get("ANALYTICS_TEST_DATABASE_URL")
CONTRACT = json.loads(
    (Path(__file__).parents[3] / "tests" / "contract" / "analytics_contract.json").read_text(
        "utf-8"
    )
)


@unittest.skipUnless(
    URL, "Đặt ANALYTICS_TEST_DATABASE_URL trỏ tới database tạm đã chạy alembic upgrade head."
)
class AnalyticsViewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(URL)
        self.connection = self.engine.connect()
        self.transaction = self.connection.begin()
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.connection.close)
        self.addCleanup(self.transaction.rollback)
        self.home, self.other = uuid.uuid4(), uuid.uuid4()
        for home in (self.home, self.other):
            for table in ("reading_1h", "reading_1d"):
                self.run_sql(
                    f"INSERT INTO analytics.{table} (bucket, series_id, home_id, last_w) VALUES "
                    "(now(), :s, :h, 7)",
                    s=uuid.uuid4(),
                    h=home,
                )
            self.run_sql(
                "INSERT INTO analytics.alert (id, home_id, kind, ts, payload) VALUES (:i, :h, 'k', "
                '\'2026-12-01 10:30+07\', \'{"start": 1, "at": 2, "value": 3, "signal": '
                '"odd_hour"}\')',
                i=uuid.uuid4(),
                h=home,
            )

    def run_sql(self, sql: str, **params):
        return self.connection.execute(text(sql), params)

    def as_reader(self, detail: str | None) -> None:
        token = uuid.uuid4()
        if detail:
            self.run_sql(
                "INSERT INTO analytics.scope_token (token, home_id, detail) VALUES (:t, :h, :d)",
                t=token,
                h=self.home,
                d=detail,
            )
        self.run_sql("SET LOCAL ROLE analytics_ro")
        self.run_sql(
            "SELECT set_config('app.copilot_token', :t, true)", t=str(token) if detail else "x"
        )

    def count(self, view: str) -> int:
        return self.run_sql(f"SELECT count(*) FROM copilot_ro.{view}").scalar()

    def test_views_have_the_contract_columns(self) -> None:
        rows = self.run_sql(
            "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = "
            "'copilot_ro'"
        )
        views: dict[str, set[str]] = {}
        for table, column in rows:
            views.setdefault(table, set()).add(column)
        self.assertEqual(views, {name: set(columns) for name, columns in CONTRACT.items()})

    def test_no_token_sees_nothing(self) -> None:
        self.as_reader(None)
        self.assertEqual([self.count(v) for v in ("reading_1d", "reading_1h", "alert")], [0, 0, 0])

    def test_daily_sees_one_home_and_no_hours(self) -> None:
        self.as_reader("daily")
        self.assertEqual(self.count("reading_1d"), 1)
        self.assertEqual(self.count("reading_1h"), 0)
        ts, payload = self.run_sql("SELECT ts, payload FROM copilot_ro.alert").one()
        self.assertEqual(payload, {"signal": "odd_hour"})
        self.assertEqual(ts.timestamp() % 86400, 17 * 3600)

    def test_hourly_sees_hours_of_its_home_only(self) -> None:
        self.as_reader("hourly")
        self.assertEqual(self.count("reading_1h"), 1)
        self.assertEqual(self.run_sql("SELECT payload FROM copilot_ro.alert").scalar()["start"], 1)

    def test_a_daily_reader_sees_no_last_power_of_the_day(self) -> None:
        for table in ("device_estimate_1d",):
            self.run_sql(
                f"INSERT INTO analytics.{table} (bucket, series_id, home_id, last_w) VALUES "
                "(now(), :s, :h, 7)",
                s=uuid.uuid4(),
                h=self.home,
            )
        for detail, seen in (("daily", None), ("hourly", 7)):
            with self.subTest(detail):
                nested = self.connection.begin_nested()
                self.as_reader(detail)
                for view in ("reading_1d", "device_estimate_1d"):
                    self.assertEqual(
                        self.run_sql(f"SELECT last_w FROM copilot_ro.{view}").scalar(), seen
                    )
                nested.rollback()

    def test_reader_cannot_reach_the_base_tables(self) -> None:
        for table in (
            "analytics.reading_1d",
            "analytics.scope_token",
            "public.database_connections",
        ):
            with self.subTest(table=table), self.assertRaises(ProgrammingError):
                nested = self.connection.begin_nested()
                try:
                    self.run_sql("SET LOCAL ROLE analytics_ro")
                    self.run_sql(f"SELECT 1 FROM {table}")
                finally:
                    nested.rollback()
