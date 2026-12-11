"""Account verification codes, step-up tokens, and security audit log.

Revision ID: b7e3c1a84d20
Revises: a1d4f7c92e50
"""

from alembic import op

revision = "b7e3c1a84d20"
down_revision = "a1d4f7c92e50"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE public.tb_account_codes (
            id uuid DEFAULT uuidv7() NOT NULL,
            user_id uuid,
            purpose text NOT NULL,
            target text,
            code_hash varchar(128) NOT NULL,
            attempts integer DEFAULT 0 NOT NULL,
            expires_at timestamptz NOT NULL,
            used_at timestamptz,
            created_at timestamptz DEFAULT now() NOT NULL,
            CONSTRAINT pk_tb_account_codes PRIMARY KEY (id),
            CONSTRAINT ck_tb_account_codes_purpose CHECK (
                purpose IN (
                    'password',
                    'email',
                    'unlink_google',
                    'totp_off',
                    'delete',
                    'step_up:password',
                    'step_up:email',
                    'step_up:unlink_google',
                    'step_up:totp_off',
                    'step_up:delete',
                    'email_change'
                )
            ),
            CONSTRAINT fk_tb_account_codes_user_id_tb_users FOREIGN KEY (user_id)
                REFERENCES public.tb_users (id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_tb_account_codes_user_purpose "
        "ON public.tb_account_codes (user_id, purpose, created_at)"
    )
    op.execute(
        """
        CREATE TABLE public.tb_account_audit (
            id uuid DEFAULT uuidv7() NOT NULL,
            user_id uuid,
            action text NOT NULL,
            ip text NOT NULL DEFAULT '',
            created_at timestamptz DEFAULT now() NOT NULL,
            CONSTRAINT pk_tb_account_audit PRIMARY KEY (id),
            CONSTRAINT fk_tb_account_audit_user_id_tb_users FOREIGN KEY (user_id)
                REFERENCES public.tb_users (id) ON DELETE CASCADE
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE public.tb_account_audit")
    op.execute("DROP TABLE public.tb_account_codes")
