"""the account deletion saga (docs/architecture/target.md, section 7.2)

Revision ID: e8b4a6d2f1c9
Revises: d2a7f4c8e1b3
"""

import sqlalchemy as sa

from alembic import op

revision = "e8b4a6d2f1c9"
down_revision = "d2a7f4c8e1b3"
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    # No foreign key to tb_users: the row outlives the user it deletes. One open saga per user.
    op.create_table(
        "tb_deletion_saga",
        sa.Column("id", sa.Uuid, server_default=sa.text("uuidv7()"), primary_key=True),
        sa.Column("user_id", sa.Uuid, nullable=False),
        sa.Column("home_id", sa.Uuid),
        sa.Column("owner_alone", sa.Boolean, server_default=sa.false(), nullable=False),
        sa.Column("state", sa.Text, nullable=False),
        sa.Column("attempts", sa.Integer, server_default="0", nullable=False),
        sa.Column("next_at", TS, server_default=sa.text("now()"), nullable=False),
        sa.Column("last_error", sa.Text),
        sa.Column("created_at", TS, server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", TS, server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "state IN ('REQUESTED','ENERGY_ERASED','COPILOT_ERASED','NOTIFICATION_ERASED',"
            "'IDENTITY_DELETED','DONE','COMPENSATED')",
            name="state",
        ),
        schema="public",
    )
    op.create_index(
        "ux_tb_deletion_saga_open",
        "tb_deletion_saga",
        ["user_id"],
        unique=True,
        schema="public",
        postgresql_where=sa.text("state NOT IN ('DONE','COMPENSATED')"),
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON public.tb_deletion_saga TO wattprint_app")


def downgrade() -> None:
    op.drop_table("tb_deletion_saga", schema="public")
