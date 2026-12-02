"""event outbox (sender) and processed-message inbox (receiver) for RabbitMQ

Revision ID: c5d1e8f3a7b4
Revises: b7d3e1a9c625
"""

import sqlalchemy as sa

from alembic import op

revision = "c5d1e8f3a7b4"
down_revision = "b7d3e1a9c625"
branch_labels = None
depends_on = None

APP = "wattprint_app"
NOW = sa.text("now()")


def upgrade() -> None:
    op.create_table(
        "tb_outbox",
        sa.Column("id", sa.Uuid, primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("routing_key", sa.Text, nullable=False),
        sa.Column("payload", sa.dialects.postgresql.JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        schema="public",
    )
    op.create_index(
        "ix_tb_outbox_unpublished",
        "tb_outbox",
        ["created_at"],
        schema="public",
        postgresql_where=sa.text("published_at IS NULL"),
    )
    op.create_table(
        "tb_processed_message",
        sa.Column("consumer", sa.Text, nullable=False),
        sa.Column("event_id", sa.Uuid, nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("consumer", "event_id"),
        schema="public",
    )
    op.execute("REVOKE ALL ON public.tb_outbox, public.tb_processed_message FROM PUBLIC")
    # UPDATE: published_at; DELETE: pruning old rows (no job yet, see wattprint_common/events.py).
    op.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON public.tb_outbox, "
        f"public.tb_processed_message TO {APP}"
    )


def downgrade() -> None:
    op.drop_table("tb_processed_message", schema="public")
    op.drop_table("tb_outbox", schema="public")
