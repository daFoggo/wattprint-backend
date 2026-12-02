"""Initial notification database: preferences, send queue, send log, inbox, idempotency.

Revision ID: 3b7e1f9a5c20
Revises:
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "3b7e1f9a5c20"
down_revision = None
branch_labels = None
depends_on = None

NOW = sa.text("now()")
UUID7 = sa.text("uuidv7()")


def upgrade() -> None:
    op.create_table(
        "tb_preference",
        sa.Column("user_id", sa.Uuid, primary_key=True),
        sa.Column("notify_anomaly", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("notify_tier", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("weekly_summary", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
    )
    op.create_table(
        "tb_notification",
        sa.Column("id", sa.Uuid, primary_key=True, server_default=UUID7),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("channel", sa.Text, nullable=False),
        sa.Column("target", sa.Text, nullable=False),
        sa.Column("user_id", sa.Uuid),
        sa.Column("ref", sa.Text, nullable=False),
        sa.Column("payload", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'")),
        sa.Column("status", sa.Text, nullable=False, server_default="PENDING"),
        sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column(
            "next_attempt_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW
        ),
        sa.Column("lease_token", sa.Uuid),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("parent_id", sa.Uuid, sa.ForeignKey("tb_notification.id", ondelete="CASCADE")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("last_error", sa.Text),
        sa.CheckConstraint("channel IN ('email','telegram')", name="channel"),
        sa.CheckConstraint(
            "status IN ('PENDING','SENDING','SENT','DEAD','SKIPPED')", name="status"
        ),
    )
    op.create_index(
        "uq_tb_notification_target_kind_ref",
        "tb_notification",
        ["target", "kind", "ref"],
        unique=True,
        postgresql_where=sa.text("parent_id IS NULL"),
    )
    op.create_index(
        "uq_tb_notification_user_kind_ref",
        "tb_notification",
        ["user_id", "kind", "ref"],
        unique=True,
        postgresql_where=sa.text("user_id IS NOT NULL"),
    )
    op.create_index(
        "ix_tb_notification_status_next_attempt_at",
        "tb_notification",
        ["status", "next_attempt_at"],
    )
    # Columns of the monolith's public.tb_outbound_log, minus its foreign keys (other services).
    op.create_table(
        "tb_outbound_log",
        sa.Column("id", sa.Uuid, primary_key=True, server_default=UUID7),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("user_id", sa.Uuid),
        sa.Column("home_id", sa.Uuid),
        sa.Column("party", sa.String(32), nullable=False),
        sa.Column("purpose", sa.String(32), nullable=False),
        sa.Column("data", sa.ARRAY(sa.Text), nullable=False),
        sa.Column("detail", sa.String(16)),
    )
    op.create_index("ix_tb_outbound_log_user_created", "tb_outbound_log", ["user_id", "created_at"])
    op.create_index("ix_tb_outbound_log_home_created", "tb_outbound_log", ["home_id", "created_at"])
    op.create_index("ix_tb_outbound_log_created", "tb_outbound_log", ["created_at"])
    op.create_table(
        "tb_processed_message",
        sa.Column("consumer", sa.Text, primary_key=True),
        sa.Column("event_id", sa.Uuid, primary_key=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
    )
    op.create_table(
        "tb_idempotency",
        sa.Column("key", sa.Text, primary_key=True),
        sa.Column("response", postgresql.JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
    )


def downgrade() -> None:
    for table in (
        "tb_idempotency",
        "tb_processed_message",
        "tb_outbound_log",
        "tb_notification",
        "tb_preference",
    ):
        op.drop_table(table)
