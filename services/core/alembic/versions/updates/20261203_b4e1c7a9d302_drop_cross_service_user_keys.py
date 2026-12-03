"""drop the keys from energy's tables to account's users (the databases split in M5)

Revision ID: b4e1c7a9d302
Revises: a6c2d9e4b7f1
"""

from alembic import op

revision = "b4e1c7a9d302"
down_revision = "a6c2d9e4b7f1"
branch_labels = None
depends_on = None

TABLES = (
    "tb_watch",
    "tb_alert_feedback",
    "tb_savings_plan",
    "tb_suggestion_feedback",
    "tb_outbound_log",
)


def upgrade() -> None:
    # erase of each service removes these rows now, not a cascade
    for table in TABLES:
        op.drop_constraint(f"fk_{table}_user_id_tb_users", table, schema="public")


def downgrade() -> None:
    # NOT VALID: rows of users that live only in account's database must not block the way back
    for table in TABLES:
        op.execute(
            f"ALTER TABLE public.{table} ADD CONSTRAINT fk_{table}_user_id_tb_users "
            "FOREIGN KEY (user_id) REFERENCES public.tb_users (id) ON DELETE CASCADE NOT VALID"
        )
