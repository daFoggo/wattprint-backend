"""keep a tool write's answer with its Idempotency-Key

Revision ID: a6c2d9e4b7f1
Revises: f3c9b1a7d5e2
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "a6c2d9e4b7f1"
down_revision = "f3c9b1a7d5e2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tb_idempotency", sa.Column("result", JSONB), schema="public")


def downgrade() -> None:
    op.drop_column("tb_idempotency", "result", schema="public")
