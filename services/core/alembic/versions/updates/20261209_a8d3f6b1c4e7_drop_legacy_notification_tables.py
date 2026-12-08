"""drop energy's old copies of notification's tables (tb_user_preference, tb_notification_log)

The notification service owns tb_preference and tb_notification in its own database since M5; no
code reads or writes these two. Dump taken first: backups/legacy-2026-12-09.sql (outside git).
The downgrade recreates both empty, with the columns, keys and grants of that dump.

Revision ID: a8d3f6b1c4e7
Revises: b4e1c7a9d302
"""

from alembic import op

revision = "a8d3f6b1c4e7"
down_revision = "b4e1c7a9d302"
branch_labels = None
depends_on = None

APP = "wattprint_app"


def upgrade() -> None:
    op.execute("DROP TABLE IF EXISTS public.tb_notification_log")
    op.execute("DROP TABLE IF EXISTS public.tb_user_preference")


def downgrade() -> None:
    op.execute(
        """
        CREATE TABLE public.tb_user_preference (
            user_id uuid NOT NULL,
            notify_anomaly boolean DEFAULT false NOT NULL,
            notify_tier boolean DEFAULT false NOT NULL,
            weekly_summary boolean DEFAULT false NOT NULL,
            updated_at timestamptz DEFAULT now() NOT NULL,
            CONSTRAINT pk_tb_user_preference PRIMARY KEY (user_id),
            CONSTRAINT fk_tb_user_preference_user_id_tb_users FOREIGN KEY (user_id)
                REFERENCES public.tb_users (id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        """
        CREATE TABLE public.tb_notification_log (
            id uuid DEFAULT uuidv7() NOT NULL,
            user_id uuid NOT NULL,
            kind varchar(32) NOT NULL,
            ref text NOT NULL,
            sent_at timestamptz DEFAULT now() NOT NULL,
            CONSTRAINT pk_tb_notification_log PRIMARY KEY (id),
            CONSTRAINT uq_tb_notification_log_user_kind_ref UNIQUE (user_id, kind, ref),
            CONSTRAINT fk_tb_notification_log_user_id_tb_users FOREIGN KEY (user_id)
                REFERENCES public.tb_users (id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON public.tb_user_preference, "
        f"public.tb_notification_log TO {APP}"
    )
