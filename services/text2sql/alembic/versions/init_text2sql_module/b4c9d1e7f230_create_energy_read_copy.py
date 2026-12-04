from collections.abc import Sequence

from alembic import op

revision: str = "b4c9d1e7f230"
down_revision: str | Sequence[str] | None = "a7d3e9c2b415"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Bản đọc số liệu của WattPrint: bảng nền ở schema analytics, view cùng tên và cùng cột với copilot_ro của energy.
ROLE = "analytics_ro"
HOME = "home_id = copilot_ro.current_home()"
HOURLY = "copilot_ro.current_detail() = 'hourly'"
SERIES = (
    "bucket timestamptz, series_id uuid, device_id uuid, kind text, avg_w float8, min_w float4, max_w float4, "
    "last_w float4, n int8, energy_wh float8, covered_minutes int8, home_id uuid NOT NULL, "
    "PRIMARY KEY (bucket, series_id)"
)
TABLES = {
    "home": "id uuid PRIMARY KEY, province_code text, home_type text, floor_area_m2 numeric, year_built int2, "
    "timezone text, tariff_plan_code text, billing_cycle_day int2, home_id uuid NOT NULL",
    "device": "id uuid PRIMARY KEY, device_type_code text, name text, room text, origin text, "
    "show_on_timeline bool, active_from timestamptz, active_to timestamptz, merged_into_id uuid, "
    "deleted_at timestamptz, home_id uuid NOT NULL",
    "series": "series_id uuid PRIMARY KEY, kind text, device_id uuid, metric text, unit text, home_id uuid NOT NULL",
    "reading_1h": SERIES,
    "reading_1d": SERIES,
    "device_estimate_1h": SERIES,
    "device_estimate_1d": SERIES,
    "bill": "id uuid PRIMARY KEY, home_id uuid NOT NULL, period_start date, period_end date, version_id uuid, "
    "kwh_total numeric, amount_before_vat numeric, vat_amount numeric, amount_total numeric, coverage numeric, "
    "tariff_straddle bool, status text, computed_at timestamptz",
    "bill_item": "id uuid PRIMARY KEY, bill_id uuid, device_id uuid, label text, kwh numeric, share numeric, "
    "amount numeric, home_id uuid NOT NULL",
    "alert": "id uuid PRIMARY KEY, home_id uuid NOT NULL, device_id uuid, kind text, severity text, "
    "ts timestamptz, payload jsonb, status text",
    "suggestion": "id uuid PRIMARY KEY, home_id uuid NOT NULL, device_id uuid, alert_id uuid, kind text, "
    "title text, body text, expected_kwh numeric, expected_amount numeric, status text, created_at timestamptz",
    "forecast_snapshot": "id uuid PRIMARY KEY, home_id uuid NOT NULL, generated_at timestamptz, "
    "horizon_date date, kwh numeric, amount numeric, tier_cross_date date, model_version text",
}
SERIES_COLUMNS = "bucket, series_id, device_id, kind, avg_w, min_w, max_w, last_w, n, energy_wh, covered_minutes"
VIEW_COLUMNS = {
    "home": "id, province_code, home_type, floor_area_m2, year_built, timezone, tariff_plan_code, billing_cycle_day",
    "device": "id, device_type_code, name, room, origin, show_on_timeline, active_from, active_to, "
    "merged_into_id, deleted_at",
    "series": "series_id, kind, device_id, metric, unit",
    "reading_1h": SERIES_COLUMNS,
    "reading_1d": SERIES_COLUMNS,
    "device_estimate_1h": SERIES_COLUMNS,
    "device_estimate_1d": SERIES_COLUMNS,
    "bill": "id, home_id, period_start, period_end, version_id, kwh_total, amount_before_vat, vat_amount, "
    "amount_total, coverage, tariff_straddle, status, computed_at",
    "bill_item": "id, bill_id, device_id, label, kwh, share, amount",
    # Cùng quy tắc che giờ như view alert của energy: mức daily chỉ thấy ngày.
    "alert": "id, home_id, device_id, kind, severity, "
    f"CASE WHEN {HOURLY} THEN date_trunc('hour', ts, 'Asia/Ho_Chi_Minh') "
    "ELSE date_trunc('day', ts, 'Asia/Ho_Chi_Minh') END AS ts, "
    f"CASE WHEN {HOURLY} THEN payload - 'at' ELSE payload - 'start' - 'at' - "
    "CASE WHEN payload ->> 'signal' = 'odd_hour' THEN 'value' ELSE '' END END AS payload, status",
    "suggestion": "id, home_id, device_id, alert_id, kind, title, body, expected_kwh, expected_amount, status, "
    "created_at",
    "forecast_snapshot": "id, home_id, generated_at, horizon_date, kwh, amount, tier_cross_date, model_version",
}
TOKEN_REGEX = "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"


def _token_function(name: str, column: str, kind: str) -> str:
    return f"""
CREATE FUNCTION copilot_ro.{name}() RETURNS {kind}
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
    SELECT t.{column} FROM analytics.scope_token t
    WHERE t.expires_at > now() AND t.token = (
        SELECT v::uuid FROM (SELECT current_setting('app.copilot_token', true) AS v) x WHERE v ~ '{TOKEN_REGEX}')
$$
"""


def upgrade() -> None:
    op.execute("CREATE SCHEMA analytics")
    op.execute("CREATE SCHEMA copilot_ro")
    op.execute("REVOKE ALL ON SCHEMA analytics, copilot_ro FROM PUBLIC")
    op.execute(
        "CREATE TABLE analytics.scope_token (token uuid PRIMARY KEY DEFAULT gen_random_uuid(), "
        "home_id uuid NOT NULL, detail text NOT NULL CHECK (detail IN ('daily', 'hourly')), "
        "expires_at timestamptz NOT NULL DEFAULT now() + interval '5 minutes')"
    )
    # Mốc lần kéo toàn bộ gần nhất của bốn bảng theo thời gian.
    op.execute("CREATE TABLE analytics.sync_state (dataset text PRIMARY KEY, full_at timestamptz NOT NULL)")
    op.execute(
        f"DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{ROLE}') THEN "
        f"CREATE ROLE {ROLE} LOGIN; END IF; END $$"
    )
    op.execute(_token_function("current_home", "home_id", "uuid"))
    op.execute(_token_function("current_detail", "detail", "text"))
    op.execute("REVOKE ALL ON FUNCTION copilot_ro.current_home(), copilot_ro.current_detail() FROM PUBLIC")
    op.execute(f"GRANT USAGE ON SCHEMA copilot_ro TO {ROLE}")
    op.execute(f"GRANT EXECUTE ON FUNCTION copilot_ro.current_home(), copilot_ro.current_detail() TO {ROLE}")
    for name, columns in TABLES.items():
        op.execute(f"CREATE TABLE analytics.{name} ({columns})")
        op.execute(f"CREATE INDEX ix_{name}_home ON analytics.{name} (home_id)")
        extra = f" AND {HOURLY}" if name.endswith("_1h") else ""
        op.execute(
            f"CREATE VIEW copilot_ro.{name} WITH (security_barrier = true) AS "
            f"SELECT {VIEW_COLUMNS[name]} FROM analytics.{name} WHERE {HOME}{extra}"
        )
        op.execute(f"GRANT SELECT ON copilot_ro.{name} TO {ROLE}")


def downgrade() -> None:
    # Role thuộc cả cụm nên được giữ lại; quyền của nó mất theo hai schema.
    op.execute("DROP SCHEMA copilot_ro CASCADE")
    op.execute("DROP SCHEMA analytics CASCADE")
