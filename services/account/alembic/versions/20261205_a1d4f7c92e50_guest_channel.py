"""Which client asked for a demo guest: mobile guests have their own cap.

Revision ID: a1d4f7c92e50
Revises: 7c4e2a91b6d3
"""

from alembic import op

revision = "a1d4f7c92e50"
down_revision = "7c4e2a91b6d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE public.tb_guest_provision "
        "ADD COLUMN channel text NOT NULL DEFAULT 'web' "
        "CONSTRAINT ck_tb_guest_provision_channel CHECK (channel IN ('web','mobile'))"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE public.tb_guest_provision DROP COLUMN channel")
