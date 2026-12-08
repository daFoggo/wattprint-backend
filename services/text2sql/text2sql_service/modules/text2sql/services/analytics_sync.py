import json
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.http import ServiceClient

from text2sql_service.settings import settings

logger = logging.getLogger("text2sql.analytics")

PAGE = 5000
WHOLE = (
    "home",
    "device",
    "series",
    "bill",
    "bill_item",
    "alert",
    "suggestion",
    "forecast_snapshot",
)
# Cửa sổ energy còn tính lại: kéo lại đúng chừng đó, còn mỗi ngày một lần thì thay toàn bộ.
LOOKBACK = {
    "reading_1h": timedelta(days=30),
    "reading_1d": timedelta(days=60),
    "device_estimate_1h": timedelta(days=30),
    "device_estimate_1d": timedelta(days=60),
}
FULL_EVERY = timedelta(hours=24)

Fetch = Callable[[str, dict[str, Any]], Awaitable[list[dict[str, Any]]]]


def _table(dataset: str) -> str:
    # As in energy: entity tables are tb_*, the time rollups keep the dataset name.
    return dataset if dataset in LOOKBACK else f"tb_{dataset}"


async def _insert(session: AsyncSession, table: str, rows: list[dict[str, Any]]) -> None:
    if rows:
        name = _table(table)
        await session.execute(
            text(
                f"INSERT INTO analytics.{name} "
                f"SELECT * FROM jsonb_populate_recordset(NULL::analytics.{name}, CAST(:rows AS "
                "jsonb))"
            ),
            {"rows": json.dumps(rows)},
        )


async def _apply_erased(session: AsyncSession, marks: list[dict[str, Any]]) -> None:
    for mark in marks:
        if mark["before"] is None:
            for table in (*WHOLE, *LOOKBACK):
                await session.execute(
                    text(f"DELETE FROM analytics.{_table(table)} WHERE home_id = :h"),
                    {"h": mark["home_id"]},
                )
        else:
            for table in LOOKBACK:
                # Chỉ ô kết thúc trước mốc: ô chứa mốc còn số đo mới, energy tính lại và trả về nó.
                width = "1 hour" if table.endswith("_1h") else "1 day"
                await session.execute(
                    text(
                        f"DELETE FROM analytics.{table} WHERE home_id = :h AND bucket + interval "
                        f"'{width}' <= :b"
                    ),
                    {"h": mark["home_id"], "b": datetime.fromisoformat(mark["before"])},
                )


async def _replace_series(session: AsyncSession, fetch: Fetch, table: str) -> int:
    fresh = await session.execute(
        text(
            "SELECT 1 FROM analytics.tb_sync_state WHERE dataset = :d "
            "AND full_at > now() - CAST(:age AS interval)"
        ),
        {"d": table, "age": FULL_EVERY},
    )
    full = not fresh.scalar()
    since = None
    if not full:
        result = await session.execute(text(f"SELECT max(bucket) FROM analytics.{table}"))
        newest = result.scalar()
        since = newest - LOOKBACK[table] if newest else None
    if since is None:
        await session.execute(text(f"DELETE FROM analytics.{table}"))
    else:
        await session.execute(
            text(f"DELETE FROM analytics.{table} WHERE bucket >= :s"), {"s": since}
        )
    params: dict[str, Any] = {"limit": PAGE} | ({"since": since.isoformat()} if since else {})
    total = 0
    while True:
        rows = await fetch(table, params)
        await _insert(session, table, rows)
        total += len(rows)
        if len(rows) < PAGE:
            break
        params |= {"after_bucket": rows[-1]["bucket"], "after_series": rows[-1]["series_id"]}
    if full:
        await session.execute(
            text(
                "INSERT INTO analytics.tb_sync_state (dataset, full_at) VALUES (:d, now()) "
                "ON CONFLICT (dataset) DO UPDATE SET full_at = excluded.full_at"
            ),
            {"d": table},
        )
    return total


# shortcut: chỉ một worker kéo; nhiều worker thì cần advisory lock quanh lượt này.
async def sync(session: AsyncSession, fetch: Fetch) -> dict[str, int]:
    # Không commit: caller commit cả lượt, lỗi giữa chừng thì bản cũ còn nguyên.
    await _apply_erased(session, await fetch("erased", {}))
    counts = {}
    for table in WHOLE:
        rows = await fetch(table, {})
        await session.execute(text(f"DELETE FROM analytics.{_table(table)}"))
        await _insert(session, table, rows)
        counts[table] = len(rows)
    for table in LOOKBACK:
        counts[table] = await _replace_series(session, fetch, table)
    await session.execute(text("DELETE FROM analytics.tb_scope_token WHERE expires_at < now()"))
    return counts


_client: ServiceClient | None = None  # one for the process, so its breaker remembers failed pulls


def reset() -> None:
    global _client
    _client = None


def _energy(base: str, key: str) -> ServiceClient:
    global _client
    if _client is None:
        # No retries: a failed pull is dropped whole and the worker pulls again next interval.
        _client = ServiceClient(
            "energy", base, headers={"X-Service-Key": key}, connect_s=1.0, total_s=30.0, retries=0
        )
    return _client


async def pull(session_factory: Callable[[], AsyncSession]) -> dict[str, int]:
    key = settings.text2sql_export_key.get_secret_value() if settings.text2sql_export_key else ""
    base = f"{settings.energy_export_url.rstrip('/')}/api/v1/internal/export/"
    client = _energy(base, key)

    async def fetch(dataset: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        response = await client.request("GET", dataset, params=params)
        response.raise_for_status()
        return response.json()

    async with session_factory() as session:
        counts = await sync(session, fetch)
        await session.commit()
    return counts
