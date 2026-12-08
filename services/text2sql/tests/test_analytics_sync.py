import os
import unittest
import uuid
from datetime import UTC, datetime, timedelta
from functools import partial
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from wattprint_common.exceptions import ServiceUnavailableError
from wattprint_common.http import ServiceClient

from text2sql_service.database import async_url
from text2sql_service.modules.text2sql.services import analytics_sync

URL = os.environ.get("ANALYTICS_TEST_DATABASE_URL")
NOW = datetime(2026, 12, 1, tzinfo=UTC)


class FakeEnergy:
    def __init__(self) -> None:
        self.data: dict[str, list] = {}
        self.calls: list[tuple[str, dict]] = []
        self.fail_on: str | None = None

    async def __call__(self, dataset: str, params: dict) -> list:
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
class AnalyticsSyncTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.engine = create_async_engine(async_url(URL))
        connection = await self.engine.connect()
        transaction = await connection.begin()
        self.session = AsyncSession(bind=connection, join_transaction_mode="create_savepoint")
        self.addAsyncCleanup(self.engine.dispose)
        self.addAsyncCleanup(connection.close)
        self.addAsyncCleanup(transaction.rollback)
        self.addAsyncCleanup(self.session.close)
        self.home, self.series = str(uuid.uuid4()), str(uuid.uuid4())
        self.energy = FakeEnergy()
        self.energy.data["home"] = [{"id": self.home, "home_id": self.home, "province_code": "HN"}]
        self.energy.data["reading_1d"] = [self.reading(days) for days in (90, 10, 0)]

    def reading(self, days_ago: int, avg: float = 1.0) -> dict:
        bucket = (NOW - timedelta(days=days_ago)).isoformat()
        return {"bucket": bucket, "series_id": self.series, "home_id": self.home, "avg_w": avg}

    async def averages(self) -> list[float]:
        rows = await self.session.execute(
            text("SELECT avg_w FROM analytics.reading_1d WHERE home_id = :h ORDER BY bucket"),
            {"h": self.home},
        )
        return list(rows.scalars())

    async def run_sync(self) -> None:
        await analytics_sync.sync(self.session, self.energy)
        await self.session.flush()

    async def test_pages_until_a_short_page(self) -> None:
        page, analytics_sync.PAGE = analytics_sync.PAGE, 2
        self.addCleanup(setattr, analytics_sync, "PAGE", page)
        await self.run_sync()
        self.assertEqual(len(await self.averages()), 3)

    async def test_later_pulls_replace_only_the_window(self) -> None:
        await self.run_sync()
        # Dòng 90 ngày trước nằm ngoài cửa sổ 60 ngày: giữ; dòng 10 ngày trước bị energy bỏ: mất.
        self.energy.data["reading_1d"] = [self.reading(0, 5.0)]
        self.energy.calls.clear()
        await self.run_sync()
        self.assertEqual(await self.averages(), [1.0, 5.0])
        since = next(p["since"] for d, p in self.energy.calls if d == "reading_1d")
        self.assertEqual(datetime.fromisoformat(since), NOW - timedelta(days=60))

    async def test_a_day_old_copy_is_replaced_whole(self) -> None:
        await self.run_sync()
        await self.session.execute(
            text("UPDATE analytics.tb_sync_state SET full_at = now() - interval '25 hours'")
        )
        self.energy.data["reading_1d"] = [self.reading(0, 5.0)]
        await self.run_sync()
        self.assertEqual(await self.averages(), [5.0])

    async def test_erase_marks(self) -> None:
        await self.run_sync()
        # energy không còn trả dòng cũ hơn cửa sổ, chỉ mốc xóa mới dọn được nó trong ngày.
        self.energy.data["reading_1d"] = [self.reading(0)]
        self.energy.data["erased"] = [
            {"home_id": self.home, "before": (NOW - timedelta(days=30)).isoformat()}
        ]
        await self.run_sync()
        self.assertEqual(len(await self.averages()), 1)
        self.energy.data = {"erased": [{"home_id": self.home, "before": None}]}
        await self.run_sync()
        self.assertEqual(await self.averages(), [])

    async def test_an_erase_mark_keeps_the_bucket_that_holds_newer_readings(self) -> None:
        # Mốc xóa 14:23 nằm trong ô ngày và ô giờ chứa cả số đo mới: energy vẫn trả hai ô đó.
        hour = NOW + timedelta(hours=14)
        self.energy.data["reading_1d"] = [self.reading(1), self.reading(0)]
        self.energy.data["reading_1h"] = [
            self.reading(0) | {"bucket": at.isoformat()} for at in (hour - timedelta(hours=1), hour)
        ]
        await self.run_sync()
        self.energy.data = {
            "erased": [{"home_id": self.home, "before": (hour + timedelta(minutes=23)).isoformat()}]
        }
        await analytics_sync._apply_erased(self.session, await self.energy("erased", {}))
        for table, kept in (("reading_1d", NOW), ("reading_1h", hour)):
            rows = await self.session.execute(
                text(f"SELECT bucket FROM analytics.{table} WHERE home_id = :h"), {"h": self.home}
            )
            self.assertEqual(list(rows.scalars()), [kept], table)

    async def test_a_failed_pull_keeps_the_old_copy(self) -> None:
        await self.run_sync()
        await self.session.commit()
        self.energy.data = {}
        self.energy.fail_on = "device_estimate_1d"
        with self.assertRaises(ConnectionError):
            await self.run_sync()
        await self.session.rollback()
        self.assertEqual(len(await self.averages()), 3)


class PullTests(unittest.IsolatedAsyncioTestCase):
    async def pull(self, handler, sync) -> MagicMock:
        config = analytics_sync.settings
        analytics_sync.reset()  # a client made by an earlier test keeps its breaker
        session = MagicMock()
        session.__aenter__.return_value = session
        session.commit = AsyncMock()
        transport = httpx.MockTransport(handler)
        with (
            patch.object(config, "energy_export_url", "http://energy.test"),
            patch.object(config, "text2sql_export_key", SecretStr("export-key")),
            patch.object(config, "text2sql_service_key", SecretStr("claim-key"), create=True),
            patch.object(
                analytics_sync, "ServiceClient", partial(ServiceClient, transport=transport)
            ),
            patch.object(analytics_sync, "sync", sync),
        ):
            await analytics_sync.pull(lambda: session)
        return session

    @staticmethod
    async def sync_homes(_session, fetch) -> dict[str, int]:
        return {"x": len(await fetch("homes", {}))}

    async def test_pull_sends_the_export_key_not_the_service_key(self) -> None:
        seen: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return httpx.Response(200, json=[])

        session = await self.pull(handler, self.sync_homes)
        self.assertEqual(seen[0].headers["X-Service-Key"], "export-key")
        self.assertEqual(str(seen[0].url), "http://energy.test/api/v1/internal/export/homes")
        session.commit.assert_awaited_once()

    async def test_a_failed_call_is_not_retried_and_nothing_is_committed(self) -> None:
        for status, error in ((503, ServiceUnavailableError), (401, httpx.HTTPStatusError)):
            seen: list[httpx.Request] = []

            def handler(request: httpx.Request, seen=seen, status=status) -> httpx.Response:
                seen.append(request)
                return httpx.Response(status)

            with self.subTest(status), self.assertRaises(error):
                await self.pull(handler, self.sync_homes)
            self.assertEqual(len(seen), 1)

    async def test_the_breaker_remembers_failures_between_pulls(self) -> None:
        seen: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return httpx.Response(503)

        await self.pull(
            lambda r: httpx.Response(200, json=[]), self.sync_homes
        )  # builds the client
        for _ in range(6):
            with self.assertRaises(ServiceUnavailableError):
                await self.reuse(handler)
        self.assertEqual(len(seen), 5)  # the sixth pull never left: one client, retries=0

    async def reuse(self, handler) -> None:
        """A pull on the client the last `pull` left behind (same breaker), with a new transport."""
        analytics_sync._client._client._transport = httpx.MockTransport(handler)
        session = MagicMock()
        session.__aenter__.return_value = session
        session.commit = AsyncMock()
        with (
            patch.object(analytics_sync.settings, "energy_export_url", "http://energy.test"),
            patch.object(analytics_sync.settings, "text2sql_export_key", SecretStr("export-key")),
            patch.object(analytics_sync, "sync", self.sync_homes),
        ):
            await analytics_sync.pull(lambda: session)
