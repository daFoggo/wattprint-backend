"""Initial copilot database: chats, documents (pgvector), outbound log, outbox, inbox.

The same tables core's tree made, without the keys into energy's and account's tables.

Revision ID: 9d5f3b82c4e7
Revises:
"""

from alembic import op

revision = "9d5f3b82c4e7"
down_revision = None
branch_labels = None
depends_on = None

ID = "id uuid DEFAULT uuidv7() NOT NULL"
NOW = "timestamptz DEFAULT now() NOT NULL"

SETUP = (
    "CREATE SCHEMA IF NOT EXISTS ai",
    "CREATE EXTENSION IF NOT EXISTS vector",
    "CREATE EXTENSION IF NOT EXISTS unaccent",
    """CREATE OR REPLACE FUNCTION public.immutable_unaccent(text) RETURNS text
    LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT SET search_path TO 'pg_catalog', 'public'
    AS $$ SELECT public.unaccent('public.unaccent'::regdictionary, $1) $$""",
)

TABLES = {
    "ai.ai_conversation": f"""{ID}, home_id uuid NOT NULL, user_id uuid NOT NULL, title text,
        created_at {NOW}, pinned boolean DEFAULT false NOT NULL, updated_at {NOW},
        CONSTRAINT pk_ai_conversation PRIMARY KEY (id)""",
    "ai.ai_message": f"""{ID}, conversation_id uuid NOT NULL, role varchar(16) NOT NULL,
        content text NOT NULL, created_at {NOW}, reply jsonb, feedback varchar(8), usage jsonb,
        CONSTRAINT pk_ai_message PRIMARY KEY (id),
        CONSTRAINT ck_ai_message_ck_ai_message_role
            CHECK (role IN ('user','assistant','tool','system')),
        CONSTRAINT ck_ai_message_feedback CHECK (feedback IN ('up','down')),
        CONSTRAINT fk_ai_message_conversation_id_ai_conversation FOREIGN KEY (conversation_id)
            REFERENCES ai.ai_conversation (id) ON DELETE CASCADE""",
    "ai.ai_speech": f"""message_id uuid NOT NULL, lang varchar(2) NOT NULL,
        voice varchar(64) NOT NULL, audio bytea NOT NULL, created_at {NOW},
        CONSTRAINT pk_ai_speech PRIMARY KEY (message_id, lang, voice),
        CONSTRAINT fk_ai_speech_message_id_ai_message FOREIGN KEY (message_id)
            REFERENCES ai.ai_message (id) ON DELETE CASCADE""",
    "ai.ai_tool_call": f"""{ID}, message_id uuid NOT NULL, tool text NOT NULL,
        input jsonb DEFAULT '{{}}'::jsonb NOT NULL, sql_text text, unit text,
        duration_ms integer, ok boolean NOT NULL,
        CONSTRAINT pk_ai_tool_call PRIMARY KEY (id),
        CONSTRAINT fk_ai_tool_call_message_id_ai_message FOREIGN KEY (message_id)
            REFERENCES ai.ai_message (id) ON DELETE CASCADE""",
    "public.tb_document": f"""{ID}, title text NOT NULL, doc_type varchar(16) NOT NULL,
        lang text DEFAULT 'vi' NOT NULL, source_url text, version text, license_note text,
        published_at date,
        CONSTRAINT pk_tb_document PRIMARY KEY (id),
        CONSTRAINT ck_tb_document_doc_type
            CHECK (doc_type IN ('standard','guide','tariff','expert_rule','other'))""",
    "public.tb_chunk": f"""{ID}, document_id uuid NOT NULL, ord integer NOT NULL,
        body text NOT NULL,
        tsv tsvector GENERATED ALWAYS AS
            (to_tsvector('simple'::regconfig, public.immutable_unaccent(body))) STORED,
        embedding public.vector(1024) NOT NULL, embedding_model text NOT NULL,
        token_count integer,
        CONSTRAINT pk_tb_chunk PRIMARY KEY (id),
        CONSTRAINT uq_tb_chunk_document_id UNIQUE (document_id, ord),
        CONSTRAINT fk_tb_chunk_document_id_tb_document FOREIGN KEY (document_id)
            REFERENCES public.tb_document (id) ON DELETE CASCADE""",
    "public.tb_outbound_log": f"""{ID}, created_at {NOW}, user_id uuid, home_id uuid,
        party varchar(32) NOT NULL, purpose varchar(32) NOT NULL, data text[] NOT NULL,
        detail varchar(16), CONSTRAINT pk_tb_outbound_log PRIMARY KEY (id)""",
    "public.tb_outbox": f"""{ID}, routing_key text NOT NULL, payload jsonb NOT NULL,
        created_at {NOW}, published_at timestamptz, CONSTRAINT pk_tb_outbox PRIMARY KEY (id)""",
    "public.tb_processed_message": f"""consumer text NOT NULL, event_id uuid NOT NULL,
        processed_at {NOW},
        CONSTRAINT pk_tb_processed_message PRIMARY KEY (consumer, event_id)""",
    "public.tb_idempotency": f"""key text NOT NULL, scope text NOT NULL, status text NOT NULL,
        created_at {NOW}, finished_at timestamptz, result jsonb,
        CONSTRAINT pk_tb_idempotency PRIMARY KEY (key),
        CONSTRAINT ck_tb_idempotency_status CHECK (status IN ('running','done','failed'))""",
}

INDEXES = (
    "CREATE INDEX ix_ai_conversation_home_id ON ai.ai_conversation (home_id)",
    "CREATE INDEX ix_ai_conversation_user_id ON ai.ai_conversation (user_id)",
    "CREATE INDEX ix_ai_conversation_user_updated ON ai.ai_conversation (user_id, updated_at)",
    "CREATE INDEX ix_ai_message_conversation_id ON ai.ai_message (conversation_id)",
    "CREATE INDEX ix_ai_tool_call_message_id ON ai.ai_tool_call (message_id)",
    "CREATE INDEX ix_chunk_embedding ON public.tb_chunk "
    "USING hnsw (embedding public.vector_cosine_ops) WITH (m = 16, ef_construction = 64)",
    "CREATE INDEX ix_chunk_tsv ON public.tb_chunk USING gin (tsv)",
    "CREATE INDEX ix_tb_outbound_log_created ON public.tb_outbound_log (created_at)",
    "CREATE INDEX ix_tb_outbound_log_home_created ON public.tb_outbound_log (home_id, created_at)",
    "CREATE INDEX ix_tb_outbound_log_user_created ON public.tb_outbound_log (user_id, created_at)",
    "CREATE INDEX ix_tb_outbox_unpublished ON public.tb_outbox (created_at) "
    "WHERE published_at IS NULL",
)


def upgrade() -> None:
    for statement in SETUP:
        op.execute(statement)
    for name, body in TABLES.items():
        op.execute(f"CREATE TABLE {name} ({body})")
    for index in INDEXES:
        op.execute(index)


def downgrade() -> None:
    for name in reversed(TABLES):
        op.execute(f"DROP TABLE {name}")
    # the extensions stay: dropping them could take objects this tree did not make
    op.execute("DROP FUNCTION public.immutable_unaccent(text)")
    op.execute("DROP SCHEMA ai")
