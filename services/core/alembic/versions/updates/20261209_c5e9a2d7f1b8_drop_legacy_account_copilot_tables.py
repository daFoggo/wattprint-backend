"""drop energy's old copies of account's and copilot's tables

Account owns tb_users, tb_consent, tb_home_member, tb_home_invite, tb_deletion_saga and
tb_guest_provision, and copilot owns ai.ai_* and tb_document / tb_chunk, each in its own database
since M5; no running code reads or writes these in energy's. Dump taken first:
backups/legacy-2026-12-09-b.sql (outside git). The downgrade recreates them empty, with the
columns, keys, indexes and grants of that dump. Left alone: schema ai and its dim_* tables, the
vector extension and immutable_unaccent().

Revision ID: c5e9a2d7f1b8
Revises: a8d3f6b1c4e7
"""

from alembic import op

revision = "c5e9a2d7f1b8"
down_revision = "a8d3f6b1c4e7"
branch_labels = None
depends_on = None

APP = "wattprint_app"
COPILOT_RO = "wattprint_copilot_ro"

# children first; no CASCADE, so a dependent nobody knows about stops the upgrade
DROP_ORDER = (
    "ai.ai_speech",
    "ai.ai_tool_call",
    "ai.ai_message",
    "ai.ai_conversation",
    "public.tb_chunk",
    "public.tb_document",
    "public.tb_home_invite",
    "public.tb_home_member",
    "public.tb_consent",
    "public.tb_deletion_saga",
    "public.tb_guest_provision",
    "public.tb_users",
)


def upgrade() -> None:
    for table in DROP_ORDER:
        op.execute(f"DROP TABLE IF EXISTS {table}")


def downgrade() -> None:
    op.execute(
        """
        CREATE TABLE public.tb_users (
            id uuid DEFAULT uuidv7() NOT NULL,
            email varchar(320) NOT NULL,
            full_name varchar(255),
            is_active boolean DEFAULT true NOT NULL,
            created_at timestamptz DEFAULT now() NOT NULL,
            keycloak_sub varchar(255),
            CONSTRAINT pk_users PRIMARY KEY (id),
            CONSTRAINT uq_tb_users_keycloak_sub UNIQUE (keycloak_sub)
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX ix_public_tb_users_email ON public.tb_users (email)")
    op.execute(
        """
        CREATE TABLE public.tb_home_member (
            home_id uuid NOT NULL,
            user_id uuid NOT NULL,
            role varchar(16) DEFAULT 'member' NOT NULL,
            joined_at timestamptz DEFAULT now() NOT NULL,
            detail varchar(8) DEFAULT 'full' NOT NULL,
            CONSTRAINT pk_home_member PRIMARY KEY (home_id, user_id),
            CONSTRAINT uq_home_member_user_id UNIQUE (user_id),
            CONSTRAINT ck_tb_home_member_ck_home_member_role
                CHECK (role IN ('owner', 'member', 'viewer')),
            CONSTRAINT ck_tb_home_member_detail CHECK (detail IN ('full', 'daily')),
            CONSTRAINT fk_home_member_home_id_home FOREIGN KEY (home_id)
                REFERENCES public.tb_home (id) ON DELETE CASCADE,
            CONSTRAINT fk_home_member_user_id_users FOREIGN KEY (user_id)
                REFERENCES public.tb_users (id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        """
        CREATE TABLE public.tb_home_invite (
            id uuid DEFAULT uuidv7() NOT NULL,
            home_id uuid NOT NULL,
            code_hash varchar(128) NOT NULL,
            role varchar(16) DEFAULT 'member' NOT NULL,
            expires_at timestamptz NOT NULL,
            used_by uuid,
            used_at timestamptz,
            CONSTRAINT pk_home_invite PRIMARY KEY (id),
            CONSTRAINT uq_home_invite_code_hash UNIQUE (code_hash),
            CONSTRAINT ck_tb_home_invite_ck_home_invite_role CHECK (role IN ('owner', 'member')),
            CONSTRAINT fk_home_invite_home_id_home FOREIGN KEY (home_id)
                REFERENCES public.tb_home (id) ON DELETE CASCADE,
            CONSTRAINT fk_home_invite_used_by_users FOREIGN KEY (used_by)
                REFERENCES public.tb_users (id)
        )
        """
    )
    op.execute("CREATE INDEX ix_public_tb_home_invite_home_id ON public.tb_home_invite (home_id)")
    op.execute("CREATE INDEX ix_public_tb_home_invite_used_by ON public.tb_home_invite (used_by)")
    op.execute(
        """
        CREATE TABLE public.tb_consent (
            id uuid DEFAULT uuidv7() NOT NULL,
            user_id uuid NOT NULL,
            purpose varchar(16) NOT NULL,
            granted boolean NOT NULL,
            version varchar(32) NOT NULL,
            created_at timestamptz DEFAULT now() NOT NULL,
            CONSTRAINT pk_tb_consent PRIMARY KEY (id),
            CONSTRAINT ck_tb_consent_purpose CHECK (purpose IN ('wappi', 'voice', 'email')),
            CONSTRAINT fk_tb_consent_user_id_tb_users FOREIGN KEY (user_id)
                REFERENCES public.tb_users (id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_tb_consent_user_purpose_created "
        "ON public.tb_consent (user_id, purpose, created_at DESC)"
    )
    op.execute(
        """
        CREATE TABLE public.tb_deletion_saga (
            id uuid DEFAULT uuidv7() NOT NULL,
            user_id uuid NOT NULL,
            home_id uuid,
            owner_alone boolean DEFAULT false NOT NULL,
            state text NOT NULL,
            attempts integer DEFAULT 0 NOT NULL,
            next_at timestamptz DEFAULT now() NOT NULL,
            last_error text,
            created_at timestamptz DEFAULT now() NOT NULL,
            updated_at timestamptz DEFAULT now() NOT NULL,
            CONSTRAINT pk_tb_deletion_saga PRIMARY KEY (id),
            CONSTRAINT ck_tb_deletion_saga_state CHECK (state IN (
                'REQUESTED', 'ENERGY_ERASED', 'COPILOT_ERASED', 'NOTIFICATION_ERASED',
                'IDENTITY_DELETED', 'DONE', 'COMPENSATED'))
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX ux_tb_deletion_saga_open ON public.tb_deletion_saga (user_id) "
        "WHERE state NOT IN ('DONE', 'COMPENSATED')"
    )
    op.execute(
        """
        CREATE TABLE public.tb_guest_provision (
            id uuid DEFAULT uuidv7() NOT NULL,
            username text NOT NULL,
            sub text,
            user_id uuid,
            state text NOT NULL,
            attempts integer DEFAULT 0 NOT NULL,
            next_at timestamptz DEFAULT now() NOT NULL,
            expires_at timestamptz,
            created_at timestamptz DEFAULT now() NOT NULL,
            updated_at timestamptz DEFAULT now() NOT NULL,
            CONSTRAINT pk_tb_guest_provision PRIMARY KEY (id),
            CONSTRAINT uq_tb_guest_provision_username UNIQUE (username),
            CONSTRAINT ck_tb_guest_provision_state
                CHECK (state IN ('PROVISIONING', 'ACTIVE', 'ORPHAN', 'EXPIRING'))
        )
        """
    )
    op.execute(
        """
        CREATE TABLE ai.ai_conversation (
            id uuid DEFAULT uuidv7() NOT NULL,
            home_id uuid NOT NULL,
            user_id uuid NOT NULL,
            title text,
            created_at timestamptz DEFAULT now() NOT NULL,
            pinned boolean DEFAULT false NOT NULL,
            updated_at timestamptz DEFAULT now() NOT NULL,
            CONSTRAINT pk_ai_conversation PRIMARY KEY (id),
            CONSTRAINT fk_ai_conversation_home_id_tb_home FOREIGN KEY (home_id)
                REFERENCES public.tb_home (id) ON DELETE CASCADE,
            CONSTRAINT fk_ai_conversation_user_id_tb_users FOREIGN KEY (user_id)
                REFERENCES public.tb_users (id) ON DELETE CASCADE
        )
        """
    )
    op.execute("CREATE INDEX ix_ai_conversation_home_id ON ai.ai_conversation (home_id)")
    op.execute("CREATE INDEX ix_ai_conversation_user_id ON ai.ai_conversation (user_id)")
    op.execute(
        "CREATE INDEX ix_ai_conversation_user_updated ON ai.ai_conversation (user_id, updated_at)"
    )
    op.execute(
        """
        CREATE TABLE ai.ai_message (
            id uuid DEFAULT uuidv7() NOT NULL,
            conversation_id uuid NOT NULL,
            role varchar(16) NOT NULL,
            content text NOT NULL,
            created_at timestamptz DEFAULT now() NOT NULL,
            reply jsonb,
            feedback varchar(8),
            usage jsonb,
            CONSTRAINT pk_ai_message PRIMARY KEY (id),
            CONSTRAINT ck_ai_message_ck_ai_message_role
                CHECK (role IN ('user', 'assistant', 'tool', 'system')),
            CONSTRAINT ck_ai_message_feedback CHECK (feedback IN ('up', 'down')),
            CONSTRAINT fk_ai_message_conversation_id_ai_conversation FOREIGN KEY (conversation_id)
                REFERENCES ai.ai_conversation (id) ON DELETE CASCADE
        )
        """
    )
    op.execute("CREATE INDEX ix_ai_message_conversation_id ON ai.ai_message (conversation_id)")
    op.execute(
        """
        CREATE TABLE ai.ai_tool_call (
            id uuid DEFAULT uuidv7() NOT NULL,
            message_id uuid NOT NULL,
            tool text NOT NULL,
            input jsonb DEFAULT '{}'::jsonb NOT NULL,
            sql_text text,
            unit text,
            duration_ms integer,
            ok boolean NOT NULL,
            CONSTRAINT pk_ai_tool_call PRIMARY KEY (id),
            CONSTRAINT fk_ai_tool_call_message_id_ai_message FOREIGN KEY (message_id)
                REFERENCES ai.ai_message (id) ON DELETE CASCADE
        )
        """
    )
    op.execute("CREATE INDEX ix_ai_tool_call_message_id ON ai.ai_tool_call (message_id)")
    op.execute(
        """
        CREATE TABLE ai.ai_speech (
            message_id uuid NOT NULL,
            lang varchar(2) NOT NULL,
            voice varchar(64) NOT NULL,
            audio bytea NOT NULL,
            created_at timestamptz DEFAULT now() NOT NULL,
            CONSTRAINT pk_ai_speech PRIMARY KEY (message_id, lang, voice),
            CONSTRAINT fk_ai_speech_message_id_ai_message FOREIGN KEY (message_id)
                REFERENCES ai.ai_message (id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        """
        CREATE TABLE public.tb_document (
            id uuid DEFAULT uuidv7() NOT NULL,
            title text NOT NULL,
            doc_type varchar(16) NOT NULL,
            lang text DEFAULT 'vi' NOT NULL,
            source_url text,
            version text,
            license_note text,
            published_at date,
            CONSTRAINT pk_tb_document PRIMARY KEY (id),
            CONSTRAINT ck_tb_document_doc_type
                CHECK (doc_type IN ('standard', 'guide', 'tariff', 'expert_rule', 'other'))
        )
        """
    )
    op.execute(
        """
        CREATE TABLE public.tb_chunk (
            id uuid DEFAULT uuidv7() NOT NULL,
            document_id uuid NOT NULL,
            ord integer NOT NULL,
            body text NOT NULL,
            tsv tsvector GENERATED ALWAYS AS
                (to_tsvector('simple'::regconfig, public.immutable_unaccent(body))) STORED,
            embedding public.vector(1024) NOT NULL,
            embedding_model text NOT NULL,
            token_count integer,
            CONSTRAINT pk_tb_chunk PRIMARY KEY (id),
            CONSTRAINT uq_tb_chunk_document_id UNIQUE (document_id, ord),
            CONSTRAINT fk_tb_chunk_document_id_tb_document FOREIGN KEY (document_id)
                REFERENCES public.tb_document (id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_chunk_embedding ON public.tb_chunk USING hnsw "
        "(embedding public.vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )
    op.execute("CREATE INDEX ix_chunk_tsv ON public.tb_chunk USING gin (tsv)")
    op.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON public.tb_users, public.tb_home_member, "
        f"public.tb_home_invite, public.tb_deletion_saga, public.tb_guest_provision, "
        f"public.tb_document, public.tb_chunk, ai.ai_conversation, ai.ai_message, "
        f"ai.ai_tool_call, ai.ai_speech TO {APP}"
    )
    op.execute(f"GRANT SELECT, INSERT ON public.tb_consent TO {APP}")
    op.execute(f"GRANT SELECT ON public.tb_document, public.tb_chunk TO {COPILOT_RO}")
