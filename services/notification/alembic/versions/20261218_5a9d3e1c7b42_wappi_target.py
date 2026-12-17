"""Notification target 'wappi': a push that opens a conversation Wappi prepared.

Revision ID: 5a9d3e1c7b42
Revises: 7f4c2a8e9b10
"""

from alembic import op

revision = "5a9d3e1c7b42"
down_revision = "7f4c2a8e9b10"
branch_labels = None
depends_on = None

OLD = "nav_target IS NULL OR nav_target IN ('alerts','bill','plan','stats')"
NEW = "nav_target IS NULL OR nav_target IN ('alerts','bill','plan','stats','wappi')"


def upgrade() -> None:
    op.drop_constraint("nav_target", "tb_notification", type_="check")
    op.create_check_constraint("nav_target", "tb_notification", NEW)


def downgrade() -> None:
    # The rows stay in the list; only their link to the conversation goes.
    op.execute("UPDATE tb_notification SET nav_target = NULL WHERE nav_target = 'wappi'")
    op.drop_constraint("nav_target", "tb_notification", type_="check")
    op.create_check_constraint("nav_target", "tb_notification", OLD)
