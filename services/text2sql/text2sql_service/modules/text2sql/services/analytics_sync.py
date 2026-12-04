import json
import logging
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session

from text2sql_service.settings import settings

logger = logging.getLogger("text2sql.analytics")

PAGE = 5000
TIMEOUT = httpx.Timeout(30.0, connect=1.0)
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

Fetch = Callable[[str, dict[str, Any]], list[dict[str, Any]]]


def _insert(session: Session, table: str, rows: list[dict[str, Any]]) -> None:
    if rows:
        session.execute(
            text(
                f"INSERT INTO analytics.{table} "
                f"SELECT * FROM jsonb_populate_recordset(NULL::analytics.{table}, CAST(:rows AS "
                "jsonb))"
            ),
            {"rows": json.dumps(rows)},
        )


def _apply_erased(session: Session, marks: list[dict[str, Any]]) -> None:
    for mark in marks:
        if mark["before"] is None:
            for table in (*WHOLE, *LOOKBACK):
                session.execute(
                    text(f"DELETE FROM analytics.{table} WHERE home_id = :h"),
                    {"h": mark["home_id"]},
                )
        else:
            for table in LOOKBACK:
                # Chỉ ô kết thúc trước mốc: ô chứa mốc còn số đo mới, energy tính lại và trả về nó.
                width = "1 hour" if table.endswith("_1h") else "1 day"
                session.execute(
                    text(
                        f"DELETE FROM analytics.{table} WHERE home_id = :h AND bucket + interval "
                        f"'{width}' <= :b"
                    ),
                    {"h": mark["home_id"], "b": mark["before"]},
                )


def _replace_series(session: Session, fetch: Fetch, table: str) -> int:
    full = not session.execute(
        text("SELECT 1 FROM analytics.sync_state WHERE dataset = :d AND full_at > now() - :age"),
        {"d": table, "age": FULL_EVERY},
    ).scalar()
    since = None
    if not full:
        newest = session.execute(text(f"SELECT max(bucket) FROM analytics.{table}")).scalar()
        since = newest - LOOKBACK[table] if newest else None
    if since is None:
        session.execute(text(f"DELETE FROM analytics.{table}"))
    else:
        session.execute(text(f"DELETE FROM analytics.{table} WHERE bucket >= :s"), {"s": since})
    params: dict[str, Any] = {"limit": PAGE} | ({"since": since.isoformat()} if since else {})
    total = 0
    while True:
        rows = fetch(table, params)
        _insert(session, table, rows)
        total += len(rows)
        if len(rows) < PAGE:
            break
        params |= {"after_bucket": rows[-1]["bucket"], "after_series": rows[-1]["series_id"]}
    if full:
        session.execute(
            text(
                "INSERT INTO analytics.sync_state (dataset, full_at) VALUES (:d, now()) "
                "ON CONFLICT (dataset) DO UPDATE SET full_at = excluded.full_at"
            ),
            {"d": table},
        )
    return total


# shortcut: chỉ một worker kéo; nhiều worker thì cần advisory lock quanh lượt này.
def sync(session: Session, fetch: Fetch) -> dict[str, int]:
    # Không commit: caller commit cả lượt, lỗi giữa chừng thì bản cũ còn nguyên.
    _apply_erased(session, fetch("erased", {}))
    counts = {}
    for table in WHOLE:
        rows = fetch(table, {})
        session.execute(text(f"DELETE FROM analytics.{table}"))
        _insert(session, table, rows)
        counts[table] = len(rows)
    for table in LOOKBACK:
        counts[table] = _replace_series(session, fetch, table)
    session.execute(text("DELETE FROM analytics.scope_token WHERE expires_at < now()"))
    return counts


def pull(session_factory: Callable[[], Session]) -> dict[str, int]:
    key = settings.text2sql_export_key.get_secret_value() if settings.text2sql_export_key else ""
    base = f"{settings.energy_export_url.rstrip('/')}/api/v1/internal/export/"
    with httpx.Client(base_url=base, headers={"X-Service-Key": key}, timeout=TIMEOUT) as client:

        def fetch(dataset: str, params: dict[str, Any]) -> list[dict[str, Any]]:
            response = client.get(dataset, params=params)
            response.raise_for_status()
            return response.json()

        with session_factory() as session:
            counts = sync(session, fetch)
            session.commit()
    return counts
