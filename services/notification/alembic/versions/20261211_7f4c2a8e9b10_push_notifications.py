"""Push notifications: device tokens, push channel, read state and display fields.

Revision ID: 7f4c2a8e9b10
Revises: 3b7e1f9a5c20
"""

import sqlalchemy as sa

from alembic import op

revision = "7f4c2a8e9b10"
down_revision = "3b7e1f9a5c20"
branch_labels = None
depends_on = None

NOW = sa.text("now()")


def upgrade() -> None:
    op.create_table(
        "tb_device_token",
        sa.Column("token", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Uuid, nullable=False),
        sa.Column("platform", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.CheckConstraint("platform IN ('android')", name="platform"),
    )
    op.create_index("ix_tb_device_token_user_id", "tb_device_token", ["user_id"])

    op.add_column("tb_notification", sa.Column("title", sa.Text, nullable=False, server_default=""))
    op.add_column("tb_notification", sa.Column("body", sa.Text, nullable=False, server_default=""))
    op.add_column("tb_notification", sa.Column("nav_target", sa.Text))
    op.add_column("tb_notification", sa.Column("read_at", sa.DateTime(timezone=True)))

    # Mail sent before this revision shows in the app list: its text, no mail prefix or link, read.
    op.execute(
        sa.text(
            r"""
            UPDATE tb_notification SET
                title = regexp_replace(coalesce(payload->>'subject', ''), '^WattPrint: ', ''),
                body = regexp_replace(
                    coalesce(payload->>'body', ''),
                    '\s*Xem( và đánh giá)? trên WattPrint\M[^\n]*\s*$', ''),
                read_at = created_at
            WHERE user_id IS NOT NULL AND channel = 'email'
            """
        )
    )
    op.create_check_constraint(
        "nav_target",
        "tb_notification",
        "nav_target IS NULL OR nav_target IN ('alerts','bill','plan','stats')",
    )
    op.drop_constraint("channel", "tb_notification", type_="check")
    op.create_check_constraint(
        "channel",
        "tb_notification",
        "channel IN ('email','telegram','push')",
    )

    op.drop_index("uq_tb_notification_target_kind_ref", table_name="tb_notification")
    op.create_index(
        "uq_tb_notification_target_kind_ref",
        "tb_notification",
        ["target", "channel", "kind", "ref"],
        unique=True,
        postgresql_where=sa.text("parent_id IS NULL"),
    )
    op.drop_index("uq_tb_notification_user_kind_ref", table_name="tb_notification")
    op.create_index(
        "uq_tb_notification_user_kind_ref",
        "tb_notification",
        ["user_id", "channel", "kind", "ref"],
        unique=True,
        postgresql_where=sa.text("user_id IS NOT NULL"),
    )
    op.create_index(
        "ix_tb_notification_user_created",
        "tb_notification",
        ["user_id", "created_at"],
        postgresql_where=sa.text("user_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_tb_notification_user_created", table_name="tb_notification")
    op.execute("DELETE FROM tb_notification WHERE channel = 'push'")
    op.drop_index("uq_tb_notification_user_kind_ref", table_name="tb_notification")
    op.create_index(
        "uq_tb_notification_user_kind_ref",
        "tb_notification",
        ["user_id", "kind", "ref"],
        unique=True,
        postgresql_where=sa.text("user_id IS NOT NULL"),
    )
    op.drop_index("uq_tb_notification_target_kind_ref", table_name="tb_notification")
    op.create_index(
        "uq_tb_notification_target_kind_ref",
        "tb_notification",
        ["target", "kind", "ref"],
        unique=True,
        postgresql_where=sa.text("parent_id IS NULL"),
    )
    op.drop_constraint("channel", "tb_notification", type_="check")
    op.create_check_constraint(
        "channel",
        "tb_notification",
        "channel IN ('email','telegram')",
    )
    op.drop_constraint("nav_target", "tb_notification", type_="check")
    op.drop_column("tb_notification", "read_at")
    op.drop_column("tb_notification", "nav_target")
    op.drop_column("tb_notification", "body")
    op.drop_column("tb_notification", "title")
    op.drop_table("tb_device_token")
