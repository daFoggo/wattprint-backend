import os
import unittest
import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from text2sql_service.modules.text2sql.services import analytics_sync

URL = os.environ.get("ANALYTICS_TEST_DATABASE_URL")
NOW = datetime(2026, 12, 1, tzinfo=UTC)


class FakeEnergy:
    def __init__(self) -> None:
        self.data: dict[str, list] = {}
        self.calls: list[tuple[str, dict]] = []
        self.fail_on: str | None = None

    def __call__(self, dataset: str, params: dict) -> list:
        self.calls.append((dataset, dict(params)))
        if dataset == self.fail_on:
            raise ConnectionError()
        rows = self.data.get(dataset, [])
        if "since" in params:
            rows = [r for r in rows if r["bucket"] >= params["since"]]
        if "after_bucket" in params:
            after = (params["after_bucket"], params["after_series"])
            rows = [r for r in rows if (r["bucket"], r["series_id"]) > after]
        return rows[: params.get("limit", len(rows))]


@unittest.skipUnless(
    URL, "Đặt ANALYTICS_TEST_DATABASE_URL trỏ tới database tạm đã chạy alembic upgrade head."
)
class AnalyticsSyncTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(URL)
        connection = self.engine.connect()
        transaction = connection.begin()
        self.session = Session(bind=connection, join_transaction_mode="create_savepoint")
        self.addCleanup(self.engine.dispose)
        self.addCleanup(connection.close)
        self.addCleanup(transaction.rollback)
        self.addCleanup(self.session.close)
        self.home, self.series = str(uuid.uuid4()), str(uuid.uuid4())
        self.energy = FakeEnergy()
        self.energy.data["home"] = [{"id": self.home, "home_id": self.home, "province_code": "HN"}]
        self.energy.data["reading_1d"] = [self.reading(days) for days in (90, 10, 0)]

    def reading(self, days_ago: int, avg: float = 1.0) -> dict:
        bucket = (NOW - timedelta(days=days_ago)).isoformat()
        return {"bucket": bucket, "series_id": self.series, "home_id": self.home, "avg_w": avg}

    def averages(self) -> list[float]:
        rows = self.session.execute(
            text("SELECT avg_w FROM analytics.reading_1d WHERE home_id = :h ORDER BY bucket"),
            {"h": self.home},
        )
        return list(rows.scalars())

    def run_sync(self) -> None:
        analytics_sync.sync(self.session, self.energy)
        self.session.flush()

    def test_pages_until_a_short_page(self) -> None:
        page, analytics_sync.PAGE = analytics_sync.PAGE, 2
        self.addCleanup(setattr, analytics_sync, "PAGE", page)
        self.run_sync()
        self.assertEqual(len(self.averages()), 3)

    def test_later_pulls_replace_only_the_window(self) -> None:
        self.run_sync()
        # Dòng 90 ngày trước nằm ngoài cửa sổ 60 ngày: giữ; dòng 10 ngày trước bị energy bỏ: mất.
        self.energy.data["reading_1d"] = [self.reading(0, 5.0)]
        self.energy.calls.clear()
        self.run_sync()
        self.assertEqual(self.averages(), [1.0, 5.0])
        since = next(p["since"] for d, p in self.energy.calls if d == "reading_1d")
        self.assertEqual(datetime.fromisoformat(since), NOW - timedelta(days=60))

    def test_a_day_old_copy_is_replaced_whole(self) -> None:
        self.run_sync()
        self.session.execute(
            text("UPDATE analytics.sync_state SET full_at = now() - interval '25 hours'")
        )
        self.energy.data["reading_1d"] = [self.reading(0, 5.0)]
        self.run_sync()
        self.assertEqual(self.averages(), [5.0])

    def test_erase_marks(self) -> None:
        self.run_sync()
        # energy không còn trả dòng cũ hơn cửa sổ, chỉ mốc xóa mới dọn được nó trong ngày.
        self.energy.data["reading_1d"] = [self.reading(0)]
        self.energy.data["erased"] = [
            {"home_id": self.home, "before": (NOW - timedelta(days=30)).isoformat()}
        ]
        self.run_sync()
        self.assertEqual(len(self.averages()), 1)
        self.energy.data = {"erased": [{"home_id": self.home, "before": None}]}
        self.run_sync()
        self.assertEqual(self.averages(), [])

    def test_an_erase_mark_keeps_the_bucket_that_holds_newer_readings(self) -> None:
        # Mốc xóa 14:23 nằm trong ô ngày và ô giờ chứa cả số đo mới: energy vẫn trả hai ô đó.
        hour = NOW + timedelta(hours=14)
        self.energy.data["reading_1d"] = [self.reading(1), self.reading(0)]
        self.energy.data["reading_1h"] = [
            self.reading(0) | {"bucket": at.isoformat()} for at in (hour - timedelta(hours=1), hour)
        ]
        self.run_sync()
        self.energy.data = {
            "erased": [{"home_id": self.home, "before": (hour + timedelta(minutes=23)).isoformat()}]
        }
        analytics_sync._apply_erased(self.session, self.energy("erased", {}))
        for table, kept in (("reading_1d", NOW), ("reading_1h", hour)):
            rows = self.session.execute(
                text(f"SELECT bucket FROM analytics.{table} WHERE home_id = :h"), {"h": self.home}
            )
            self.assertEqual(list(rows.scalars()), [kept], table)

    def test_a_failed_pull_keeps_the_old_copy(self) -> None:
        self.run_sync()
        self.session.commit()
        self.energy.data = {}
        self.energy.fail_on = "device_estimate_1d"
        with self.assertRaises(ConnectionError):
            self.run_sync()
        self.session.rollback()
        self.assertEqual(len(self.averages()), 3)


class PullKeyTests(unittest.TestCase):
    def test_pull_sends_the_export_key_not_the_service_key(self) -> None:
        import httpx
        from pydantic import SecretStr

        seen: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return httpx.Response(200, json=[])

        real = httpx.Client
        transport = httpx.MockTransport(handler)
        config = analytics_sync.settings
        with (
            patch.object(config, "energy_export_url", "http://energy.test"),
            patch.object(config, "text2sql_export_key", SecretStr("export-key")),
            patch.object(config, "text2sql_service_key", SecretStr("claim-key"), create=True),
            patch.object(
                analytics_sync.httpx, "Client", lambda **kw: real(transport=transport, **kw)
            ),
            patch.object(analytics_sync, "sync", lambda _s, fetch: {"x": len(fetch("homes", {}))}),
        ):
            analytics_sync.pull(lambda: MagicMock())
        self.assertEqual(seen[0].headers["X-Service-Key"], "export-key")
