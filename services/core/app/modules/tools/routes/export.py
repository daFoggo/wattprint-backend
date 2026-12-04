"""What text2sql copies into its own database (docs/system/architecture/target.md 7.5): the rows
behind the copilot_ro views, each with the home_id its views filter on. Columns are pinned by
tests/analytics_contract.json on both sides."""

import hmac
import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from sqlalchemy import text

from app.config import settings
from app.dependencies import DbSession


def _require_key(x_service_key: Annotated[str | None, Header()] = None) -> None:
    # Its own key, not the claim or internal key: it reads the export and nothing else.
    expected = settings.text2sql_export_key
    if not expected or not hmac.compare_digest((x_service_key or "").encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="bad service key")


router = APIRouter(
    prefix="/internal/export",
    tags=["internal"],
    include_in_schema=False,
    dependencies=[Depends(_require_key)],
)

# A device an alert or suggestion names must belong to the same home (as copilot_ro).
_OWN_DEVICE = (
    "({a}.device_id IS NULL OR EXISTS (SELECT 1 FROM public.tb_device d "
    "WHERE d.id = {a}.device_id AND d.home_id = {a}.home_id))"
)

TABLES = {
    "home": """SELECT id, id AS home_id, province_code, home_type, floor_area_m2, year_built,
        timezone, tariff_plan_code, billing_cycle_day FROM public.tb_home""",
    "device": """SELECT id, home_id, device_type_code, name, room, origin, show_on_timeline,
        active_from, active_to, merged_into_id, deleted_at FROM public.tb_device
        WHERE home_id IS NOT NULL""",
    "series": """SELECT series_id, home_id, kind, device_id, metric, unit FROM public.tb_series
        WHERE home_id IS NOT NULL""",
    "bill": """SELECT id, home_id, period_start, period_end, version_id, kwh_total,
        amount_before_vat, vat_amount, amount_total, coverage, tariff_straddle, status, computed_at
        FROM public.tb_bill""",
    "bill_item": """SELECT i.id, b.home_id, i.bill_id, i.device_id, i.label, i.kwh, i.share,
        i.amount FROM public.tb_bill_item i JOIN public.tb_bill b ON b.id = i.bill_id""",
    "alert": f"""SELECT a.id, a.home_id, a.device_id, a.kind, a.severity, a.ts, a.payload,
        a.status FROM public.tb_alert a WHERE {_OWN_DEVICE.format(a="a")}""",
    "suggestion": f"""SELECT g.id, g.home_id, g.device_id, g.alert_id, g.kind, g.title, g.body,
        g.expected_kwh, g.expected_amount, g.status, g.created_at
        FROM public.tb_suggestion g WHERE {_OWN_DEVICE.format(a="g")}""",
    "forecast_snapshot": """SELECT id, home_id, generated_at, horizon_date, kwh, amount,
        tier_cross_date, model_version FROM public.tb_forecast_snapshot""",
}
SERIES_TABLES = ("reading_1h", "reading_1d", "device_estimate_1h", "device_estimate_1d")


def _series_sql(table: str, since: bool, after: bool) -> str:
    where = ["s.home_id IS NOT NULL"]
    if since:
        where.append("r.bucket >= :since")
    if after:
        where.append("(r.bucket, r.series_id) > (:after_bucket, :after_series)")
    return (
        "SELECT r.bucket, r.series_id, s.home_id, s.device_id, s.kind, r.avg_w, r.min_w, "
        "r.max_w, r.last_w, r.n, r.energy_wh, r.covered_minutes "
        f"FROM public.{table} r JOIN public.tb_series s ON s.series_id = r.series_id "
        f"WHERE {' AND '.join(where)} ORDER BY r.bucket, r.series_id LIMIT :limit"
    )


async def _json(db: DbSession, sql: str, **params) -> Response:
    body = await db.scalar(text(f"SELECT coalesce(json_agg(q), '[]')::text FROM ({sql}) q"), params)
    return Response(body, media_type="application/json")


@router.get("/erased")
async def export_erased(db: DbSession) -> Response:
    """Homes (`before` null) or their history older than `before` that an erase removed."""
    return await _json(db, "SELECT home_id, before FROM public.tb_erased_home ORDER BY erased_at")


@router.get("/{dataset}")
async def export_dataset(
    dataset: str,
    db: DbSession,
    since: datetime | None = None,
    after_bucket: datetime | None = None,
    after_series: uuid.UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=20000)] = 5000,
) -> Response:
    """A small table comes whole; a time series in pages keyed by (bucket, series_id)."""
    if dataset in TABLES:
        return await _json(db, TABLES[dataset])
    if dataset not in SERIES_TABLES:
        raise HTTPException(status_code=404, detail="unknown dataset")
    after = after_bucket is not None and after_series is not None
    params: dict = {"limit": limit}
    if since is not None:
        params["since"] = since
    if after:
        params |= {"after_bucket": after_bucket, "after_series": after_series}
    return await _json(db, _series_sql(dataset, since is not None, after), **params)
