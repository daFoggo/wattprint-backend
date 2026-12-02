"""the guest demo account provisioning table (docs/architecture/target.md, section 7.3)

Revision ID: f3c9b1a7d5e2
Revises: e8b4a6d2f1c9
"""

import sqlalchemy as sa

from alembic import op

revision = "f3c9b1a7d5e2"
down_revision = "e8b4a6d2f1c9"
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    # No foreign key to tb_users: the row is written before the user exists and outlives it.
    op.create_table(
        "tb_guest_provision",
        sa.Column("id", sa.Uuid, server_default=sa.text("uuidv7()"), primary_key=True),
        sa.Column("username", sa.Text, nullable=False, unique=True),
        sa.Column("sub", sa.Text),
        sa.Column("user_id", sa.Uuid),
        sa.Column("state", sa.Text, nullable=False),
        sa.Column("attempts", sa.Integer, server_default="0", nullable=False),
        sa.Column("next_at", TS, server_default=sa.text("now()"), nullable=False),
        sa.Column("expires_at", TS),
        sa.Column("created_at", TS, server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", TS, server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "state IN ('PROVISIONING','ACTIVE','ORPHAN','EXPIRING')", name="state"
        ),
        schema="public",
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON public.tb_guest_provision TO wattprint_app")
    # Guests made before this table: the sweep must still find them, at their old expiry.
    op.execute(
        "INSERT INTO public.tb_guest_provision (username, sub, user_id, state, expires_at) "
        "SELECT email, keycloak_sub, id, 'ACTIVE', created_at + interval '24 hours' "
        "FROM public.tb_users WHERE email LIKE '%@guest.wattprint.local'"
    )


def downgrade() -> None:
    op.drop_table("tb_guest_provision", schema="public")
