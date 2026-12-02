"""what an erase leaves behind: the erased homes, and the erase calls already served

Revision ID: d2a7f4c8e1b3
Revises: c5d1e8f3a7b4
"""

import sqlalchemy as sa

from alembic import op

revision = "d2a7f4c8e1b3"
down_revision = "c5d1e8f3a7b4"
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    # No foreign key: the home is gone. A null `before` is the whole home.
    op.create_table(
        "tb_erased_home",
        sa.Column("id", sa.Uuid, server_default=sa.text("uuidv7()"), primary_key=True),
        sa.Column("home_id", sa.Uuid, nullable=False),
        sa.Column("before", TS),
        sa.Column("erased_at", TS, server_default=sa.text("now()"), nullable=False),
        schema="public",
    )
    op.create_index(
        "ux_tb_erased_home_whole",
        "tb_erased_home",
        ["home_id"],
        unique=True,
        schema="public",
        postgresql_where=sa.text("before IS NULL"),
    )
    op.create_table(
        "tb_idempotency",
        sa.Column("key", sa.Text, primary_key=True),
        sa.Column("scope", sa.Text, nullable=False),
        sa.Column("status", sa.Text, nullable=False),
        sa.Column("created_at", TS, server_default=sa.text("now()"), nullable=False),
        sa.Column("finished_at", TS),
        sa.CheckConstraint("status IN ('running', 'done', 'failed')", name="status"),
        schema="public",
    )
    for table in ("tb_erased_home", "tb_idempotency"):
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON public.{table} TO wattprint_app")


def downgrade() -> None:
    op.drop_table("tb_idempotency", schema="public")
    op.drop_table("tb_erased_home", schema="public")
