"""Initial account database: users, consent, homes membership, sagas, outbox, inbox.

The same tables core's tree made, without the keys into energy's tb_home.

Revision ID: 7c4e2a91b6d3
Revises:
"""

from alembic import op

revision = "7c4e2a91b6d3"
down_revision = None
branch_labels = None
depends_on = None

ID = "id uuid DEFAULT uuidv7() NOT NULL"
NOW = "timestamptz DEFAULT now() NOT NULL"

TABLES = {
    "tb_users": f"""{ID}, email varchar(320) NOT NULL, full_name varchar(255),
        is_active boolean DEFAULT true NOT NULL, created_at {NOW}, keycloak_sub varchar(255),
        CONSTRAINT pk_users PRIMARY KEY (id),
        CONSTRAINT uq_tb_users_keycloak_sub UNIQUE (keycloak_sub)""",
    "tb_consent": f"""{ID}, user_id uuid NOT NULL, purpose varchar(16) NOT NULL,
        granted boolean NOT NULL, version varchar(32) NOT NULL, created_at {NOW},
        CONSTRAINT pk_tb_consent PRIMARY KEY (id),
        CONSTRAINT ck_tb_consent_purpose CHECK (purpose IN ('wappi','voice','email')),
        CONSTRAINT fk_tb_consent_user_id_tb_users FOREIGN KEY (user_id)
            REFERENCES public.tb_users (id) ON DELETE CASCADE""",
    "tb_home_member": f"""home_id uuid NOT NULL, user_id uuid NOT NULL,
        role varchar(16) DEFAULT 'member' NOT NULL, joined_at {NOW},
        detail varchar(8) DEFAULT 'full' NOT NULL,
        CONSTRAINT pk_home_member PRIMARY KEY (home_id, user_id),
        CONSTRAINT uq_home_member_user_id UNIQUE (user_id),
        CONSTRAINT ck_tb_home_member_ck_home_member_role
            CHECK (role IN ('owner','member','viewer')),
        CONSTRAINT ck_tb_home_member_detail CHECK (detail IN ('full','daily')),
        CONSTRAINT fk_home_member_user_id_users FOREIGN KEY (user_id)
            REFERENCES public.tb_users (id) ON DELETE CASCADE""",
    "tb_home_invite": f"""{ID}, home_id uuid NOT NULL, code_hash varchar(128) NOT NULL,
        role varchar(16) DEFAULT 'member' NOT NULL, expires_at timestamptz NOT NULL,
        used_by uuid, used_at timestamptz,
        CONSTRAINT pk_home_invite PRIMARY KEY (id),
        CONSTRAINT uq_home_invite_code_hash UNIQUE (code_hash),
        CONSTRAINT ck_tb_home_invite_ck_home_invite_role CHECK (role IN ('owner','member')),
        CONSTRAINT fk_home_invite_used_by_users FOREIGN KEY (used_by)
            REFERENCES public.tb_users (id)""",
    "tb_deletion_saga": f"""{ID}, user_id uuid NOT NULL, home_id uuid,
        owner_alone boolean DEFAULT false NOT NULL, state text NOT NULL,
        attempts integer DEFAULT 0 NOT NULL, next_at {NOW}, last_error text,
        created_at {NOW}, updated_at {NOW},
        CONSTRAINT pk_tb_deletion_saga PRIMARY KEY (id),
        CONSTRAINT ck_tb_deletion_saga_state CHECK (state IN ('REQUESTED','ENERGY_ERASED',
            'COPILOT_ERASED','NOTIFICATION_ERASED','IDENTITY_DELETED','DONE','COMPENSATED'))""",
    "tb_guest_provision": f"""{ID}, username text NOT NULL, sub text, user_id uuid,
        state text NOT NULL, attempts integer DEFAULT 0 NOT NULL, next_at {NOW},
        expires_at timestamptz, created_at {NOW}, updated_at {NOW},
        CONSTRAINT pk_tb_guest_provision PRIMARY KEY (id),
        CONSTRAINT uq_tb_guest_provision_username UNIQUE (username),
        CONSTRAINT ck_tb_guest_provision_state
            CHECK (state IN ('PROVISIONING','ACTIVE','ORPHAN','EXPIRING'))""",
    "tb_outbox": f"""{ID}, routing_key text NOT NULL, payload jsonb NOT NULL, created_at {NOW},
        published_at timestamptz, CONSTRAINT pk_tb_outbox PRIMARY KEY (id)""",
    "tb_processed_message": f"""consumer text NOT NULL, event_id uuid NOT NULL,
        processed_at {NOW},
        CONSTRAINT pk_tb_processed_message PRIMARY KEY (consumer, event_id)""",
}

INDEXES = (
    "CREATE UNIQUE INDEX ix_public_tb_users_email ON public.tb_users (email)",
    "CREATE INDEX ix_tb_consent_user_purpose_created "
    "ON public.tb_consent (user_id, purpose, created_at DESC)",
    "CREATE INDEX ix_public_tb_home_invite_home_id ON public.tb_home_invite (home_id)",
    "CREATE INDEX ix_public_tb_home_invite_used_by ON public.tb_home_invite (used_by)",
    "CREATE UNIQUE INDEX ux_tb_deletion_saga_open ON public.tb_deletion_saga (user_id) "
    "WHERE state NOT IN ('DONE','COMPENSATED')",
    "CREATE INDEX ix_tb_outbox_unpublished ON public.tb_outbox (created_at) "
    "WHERE published_at IS NULL",
)


def upgrade() -> None:
    for name, body in TABLES.items():
        op.execute(f"CREATE TABLE public.{name} ({body})")
    for index in INDEXES:
        op.execute(index)


def downgrade() -> None:
    for name in reversed(TABLES):
        op.execute(f"DROP TABLE public.{name}")
