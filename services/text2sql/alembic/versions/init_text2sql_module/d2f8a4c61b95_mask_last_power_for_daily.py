from collections.abc import Sequence

from alembic import op

revision: str = "d2f8a4c61b95"
down_revision: str | Sequence[str] | None = "b4c9d1e7f230"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Như view _1d của energy: mức daily không thấy mẫu cuối trong ngày (của hôm nay là công suất đang dùng).
TABLES = ("reading_1d", "device_estimate_1d")
MASKED = "CASE WHEN copilot_ro.current_detail() = 'hourly' THEN last_w END AS last_w"


def _views(last_w: str) -> None:
    for name in TABLES:
        op.execute(
            f"CREATE OR REPLACE VIEW copilot_ro.{name} WITH (security_barrier = true) AS "
            f"SELECT bucket, series_id, device_id, kind, avg_w, min_w, max_w, {last_w}, n, energy_wh, "
            f"covered_minutes FROM analytics.{name} WHERE home_id = copilot_ro.current_home()"
        )


def upgrade() -> None:
    _views(MASKED)


def downgrade() -> None:
    _views("last_w")
