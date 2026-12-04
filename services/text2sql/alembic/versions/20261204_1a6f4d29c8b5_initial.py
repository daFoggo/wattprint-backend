"""Initial text2sql database: the service's tables, the read copy and its copilot_ro views.

The copilot_ro views keep the names and columns of energy's, which is what the LLM sees.

Revision ID: 1a6f4d29c8b5
Revises:
"""

from alembic import op

revision = "1a6f4d29c8b5"
down_revision = None
branch_labels = None
depends_on = None

# Same objects as the service's models; `alembic check` keeps them so.
STATEMENTS = (
    """
    CREATE TABLE public.tb_business_canvases (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        connection_id uuid NOT NULL,
        layout text NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_business_domain_tables (
        domain_id uuid NOT NULL,
        table_dictionary_id uuid NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_business_domains (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        name character varying(255) NOT NULL,
        description text,
        color character varying(16)
    )
    """,
    """
    CREATE TABLE public.tb_column_aggregations (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        column_dictionary_id uuid NOT NULL,
        aggregation character varying(16) NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_column_dictionaries (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        column_id uuid NOT NULL,
        display_name character varying(255) NOT NULL,
        description text,
        business_term text,
        semantic_role character varying(16),
        temporal_kind character varying(16),
        unit character varying(128),
        format character varying(128),
        is_primary_key boolean,
        is_unique boolean DEFAULT false NOT NULL,
        referenced_column_id uuid,
        contains_pii boolean DEFAULT false NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_column_synonyms (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        column_dictionary_id uuid NOT NULL,
        synonym character varying(100) NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_data_layers (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        name character varying(255) NOT NULL,
        description text,
        color character varying(16),
        sort_order integer DEFAULT 0 NOT NULL,
        level integer DEFAULT 0 NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_database_columns (
        id uuid DEFAULT uuidv7() NOT NULL,
        table_id uuid NOT NULL,
        name character varying(255) NOT NULL,
        data_type text NOT NULL,
        ordinal_position integer NOT NULL,
        is_nullable boolean NOT NULL,
        is_primary_key boolean DEFAULT false NOT NULL,
        default_value text,
        description text,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_database_connections (
        id uuid DEFAULT uuidv7() NOT NULL,
        name character varying(255) NOT NULL,
        dialect character varying(64) NOT NULL,
        driver character varying(64),
        uri_ciphertext text NOT NULL,
        is_active boolean DEFAULT true NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        schema_includes json DEFAULT '[]'::json NOT NULL,
        schema_excludes json DEFAULT '[]'::json NOT NULL,
        table_includes json DEFAULT '[]'::json NOT NULL,
        table_excludes json DEFAULT '[]'::json NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_database_schemas (
        id uuid DEFAULT uuidv7() NOT NULL,
        connection_id uuid NOT NULL,
        name character varying(255) NOT NULL,
        last_synced_at timestamp with time zone DEFAULT now() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_database_tables (
        id uuid DEFAULT uuidv7() NOT NULL,
        schema_id uuid NOT NULL,
        name character varying(255) NOT NULL,
        table_type character varying(32) NOT NULL,
        description text,
        last_synced_at timestamp with time zone DEFAULT now() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_expert_rule_domains (
        rule_id uuid NOT NULL,
        domain_id uuid NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_expert_rule_glossary_links (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        revision_id uuid NOT NULL,
        term_id uuid NOT NULL,
        glossary_revision_id uuid NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_expert_rule_metric_links (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        revision_id uuid NOT NULL,
        metric_id uuid NOT NULL,
        fingerprint character varying(64) NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_expert_rule_revisions (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        rule_id uuid NOT NULL,
        number integer NOT NULL,
        description text,
        conditions json NOT NULL,
        exceptions json NOT NULL,
        examples json NOT NULL,
        status character varying(16) DEFAULT 'draft'::character varying NOT NULL,
        CONSTRAINT ck_tb_expert_rule_revisions_status_valid CHECK (((status)::text = ANY
            ((ARRAY['draft'::character varying, 'approved'::character varying,
            'revoked'::character varying])::text[])))
    )
    """,
    """
    CREATE TABLE public.tb_expert_rules (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        connection_id uuid NOT NULL,
        table_id uuid NOT NULL,
        name character varying(255) NOT NULL,
        normalized_name character varying(255) NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_glossary_links (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        revision_id uuid NOT NULL,
        kind character varying(16) NOT NULL,
        table_id uuid,
        column_id uuid,
        metric_id uuid,
        CONSTRAINT ck_tb_glossary_links_kind_valid CHECK (((kind)::text = ANY
            ((ARRAY['table'::character varying, 'column'::character varying, 'metric'::character
            varying])::text[]))),
        CONSTRAINT ck_tb_glossary_links_target_valid CHECK (((((kind)::text = 'table'::text) AND
            (table_id IS NOT NULL) AND (column_id IS NULL) AND (metric_id IS NULL)) OR
            (((kind)::text = 'column'::text) AND (table_id IS NULL) AND (column_id IS NOT NULL)
            AND (metric_id IS NULL)) OR (((kind)::text = 'metric'::text) AND (table_id IS NULL)
            AND (column_id IS NULL) AND (metric_id IS NOT NULL))))
    )
    """,
    """
    CREATE TABLE public.tb_glossary_revisions (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        term_id uuid NOT NULL,
        number integer NOT NULL,
        definition text NOT NULL,
        synonyms json NOT NULL,
        status character varying(16) DEFAULT 'draft'::character varying NOT NULL,
        CONSTRAINT ck_tb_glossary_revisions_status_valid CHECK (((status)::text = ANY
            ((ARRAY['draft'::character varying, 'approved'::character varying,
            'revoked'::character varying])::text[])))
    )
    """,
    """
    CREATE TABLE public.tb_glossary_term_domains (
        term_id uuid NOT NULL,
        domain_id uuid NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_glossary_terms (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        connection_id uuid NOT NULL,
        canonical_name character varying(255) NOT NULL,
        normalized_name character varying(255) NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_indicator_aggregations (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        table_dictionary_id uuid NOT NULL,
        source_code character varying(64) NOT NULL,
        aggregation character varying(16) NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_lineage_canvases (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        connection_id uuid NOT NULL,
        layout text NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_lineage_edges (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        source_table_dictionary_id uuid NOT NULL,
        target_table_dictionary_id uuid NOT NULL,
        kind character varying(16) NOT NULL,
        label character varying(32),
        is_hidden boolean DEFAULT false NOT NULL,
        is_manual boolean DEFAULT true NOT NULL,
        color character varying(16)
    )
    """,
    """
    CREATE TABLE public.tb_metric_domains (
        metric_id uuid NOT NULL,
        domain_id uuid NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_metrics (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        name character varying(255) NOT NULL,
        label character varying(255),
        expression text NOT NULL,
        description text,
        format character varying(128),
        currency character varying(16),
        metric_type character varying(64),
        warning_text text,
        is_active boolean DEFAULT true NOT NULL,
        table_id uuid
    )
    """,
    """
    CREATE TABLE public.tb_table_column_roles (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        table_dictionary_id uuid NOT NULL,
        role character varying(32) NOT NULL,
        qualifier character varying(32),
        column_id uuid NOT NULL
    )
    """,
    """
    CREATE TABLE public.tb_table_dictionaries (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        table_id uuid NOT NULL,
        display_name character varying(255) NOT NULL,
        description text,
        grain_description text,
        table_kind character varying(32),
        layout character varying(32) DEFAULT 'wide'::character varying NOT NULL,
        indicator_catalog_id uuid,
        contains_pii boolean DEFAULT false NOT NULL,
        layer_id uuid
    )
    """,
    """
    CREATE TABLE public.tb_table_time_grains (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by_id uuid,
        updated_by_id uuid,
        table_dictionary_id uuid NOT NULL,
        row_kind_value character varying(255),
        label character varying(255),
        time_grain character varying(16) NOT NULL
    )
    """,
    """
    CREATE TABLE technical.tb_text2sql_chat_checkpoints (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        connection_id uuid NOT NULL,
        user_id character varying(255),
        snapshot bytea NOT NULL,
        expires_at timestamp with time zone NOT NULL,
        masked_values json
    )
    """,
    """
    CREATE TABLE technical.tb_text2sql_ingestion_jobs (
        id uuid DEFAULT uuidv7() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        connection_id uuid NOT NULL,
        topic character varying(32) NOT NULL,
        source character varying(16) NOT NULL,
        status character varying(16) DEFAULT 'pending'::character varying NOT NULL,
        attempts integer DEFAULT 0 NOT NULL,
        run_after timestamp with time zone NOT NULL,
        started_at timestamp with time zone,
        finished_at timestamp with time zone,
        last_error text,
        result json,
        CONSTRAINT ck_tb_text2sql_ingestion_jobs_source_valid CHECK (((source)::text = ANY
            ((ARRAY['event'::character varying, 'schedule'::character varying,
            'manual'::character varying])::text[]))),
        CONSTRAINT ck_tb_text2sql_ingestion_jobs_status_valid CHECK (((status)::text = ANY
            ((ARRAY['pending'::character varying, 'running'::character varying,
            'succeeded'::character varying, 'failed'::character varying, 'superseded'::character
            varying])::text[])))
    )
    """,
    """
    ALTER TABLE public.tb_business_canvases
        ADD CONSTRAINT pk_tb_business_canvases PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_business_domain_tables
        ADD CONSTRAINT pk_tb_business_domain_tables PRIMARY KEY (domain_id, table_dictionary_id)
    """,
    """
    ALTER TABLE public.tb_business_domains
        ADD CONSTRAINT pk_tb_business_domains PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_column_aggregations
        ADD CONSTRAINT pk_tb_column_aggregations PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_column_dictionaries
        ADD CONSTRAINT pk_tb_column_dictionaries PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_column_synonyms
        ADD CONSTRAINT pk_tb_column_synonyms PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_data_layers
        ADD CONSTRAINT pk_tb_data_layers PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_database_columns
        ADD CONSTRAINT pk_tb_database_columns PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_database_connections
        ADD CONSTRAINT pk_tb_database_connections PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_database_schemas
        ADD CONSTRAINT pk_tb_database_schemas PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_database_tables
        ADD CONSTRAINT pk_tb_database_tables PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_expert_rule_domains
        ADD CONSTRAINT pk_tb_expert_rule_domains PRIMARY KEY (rule_id, domain_id)
    """,
    """
    ALTER TABLE public.tb_expert_rule_glossary_links
        ADD CONSTRAINT pk_tb_expert_rule_glossary_links PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_expert_rule_metric_links
        ADD CONSTRAINT pk_tb_expert_rule_metric_links PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_expert_rule_revisions
        ADD CONSTRAINT pk_tb_expert_rule_revisions PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_expert_rules
        ADD CONSTRAINT pk_tb_expert_rules PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_glossary_links
        ADD CONSTRAINT pk_tb_glossary_links PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_glossary_revisions
        ADD CONSTRAINT pk_tb_glossary_revisions PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_glossary_term_domains
        ADD CONSTRAINT pk_tb_glossary_term_domains PRIMARY KEY (term_id, domain_id)
    """,
    """
    ALTER TABLE public.tb_glossary_terms
        ADD CONSTRAINT pk_tb_glossary_terms PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_indicator_aggregations
        ADD CONSTRAINT pk_tb_indicator_aggregations PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_lineage_canvases
        ADD CONSTRAINT pk_tb_lineage_canvases PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_lineage_edges
        ADD CONSTRAINT pk_tb_lineage_edges PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_metric_domains
        ADD CONSTRAINT pk_tb_metric_domains PRIMARY KEY (metric_id, domain_id)
    """,
    """
    ALTER TABLE public.tb_metrics
        ADD CONSTRAINT pk_tb_metrics PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_table_column_roles
        ADD CONSTRAINT pk_tb_table_column_roles PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_table_dictionaries
        ADD CONSTRAINT pk_tb_table_dictionaries PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_table_time_grains
        ADD CONSTRAINT pk_tb_table_time_grains PRIMARY KEY (id)
    """,
    """
    ALTER TABLE public.tb_expert_rule_glossary_links
        ADD CONSTRAINT uq_expert_rule_glossary_link UNIQUE (revision_id, term_id)
    """,
    """
    ALTER TABLE public.tb_expert_rule_metric_links
        ADD CONSTRAINT uq_expert_rule_metric_link UNIQUE (revision_id, metric_id)
    """,
    """
    ALTER TABLE public.tb_expert_rules
        ADD CONSTRAINT uq_expert_rule_name UNIQUE (connection_id, normalized_name)
    """,
    """
    ALTER TABLE public.tb_expert_rule_revisions
        ADD CONSTRAINT uq_expert_rule_revision_number UNIQUE (rule_id, number)
    """,
    """
    ALTER TABLE public.tb_glossary_links
        ADD CONSTRAINT uq_glossary_link_column UNIQUE (revision_id, column_id)
    """,
    """
    ALTER TABLE public.tb_glossary_links
        ADD CONSTRAINT uq_glossary_link_metric UNIQUE (revision_id, metric_id)
    """,
    """
    ALTER TABLE public.tb_glossary_links
        ADD CONSTRAINT uq_glossary_link_table UNIQUE (revision_id, table_id)
    """,
    """
    ALTER TABLE public.tb_glossary_revisions
        ADD CONSTRAINT uq_glossary_revision_number UNIQUE (term_id, number)
    """,
    """
    ALTER TABLE public.tb_glossary_terms
        ADD CONSTRAINT uq_glossary_term_name UNIQUE (connection_id, normalized_name)
    """,
    """
    ALTER TABLE public.tb_business_canvases
        ADD CONSTRAINT uq_tb_business_canvases_connection_id UNIQUE (connection_id)
    """,
    """
    ALTER TABLE public.tb_business_domains
        ADD CONSTRAINT uq_tb_business_domains_name UNIQUE (name)
    """,
    """
    ALTER TABLE public.tb_column_aggregations
        ADD CONSTRAINT uq_tb_column_aggregations_column_dictionary_id UNIQUE
            (column_dictionary_id, aggregation)
    """,
    """
    ALTER TABLE public.tb_column_dictionaries
        ADD CONSTRAINT uq_tb_column_dictionaries_column_id UNIQUE (column_id)
    """,
    """
    ALTER TABLE public.tb_column_synonyms
        ADD CONSTRAINT uq_tb_column_synonyms_column_dictionary_id UNIQUE (column_dictionary_id,
            synonym)
    """,
    """
    ALTER TABLE public.tb_data_layers
        ADD CONSTRAINT uq_tb_data_layers_name UNIQUE (name)
    """,
    """
    ALTER TABLE public.tb_database_columns
        ADD CONSTRAINT uq_tb_database_columns_table_id UNIQUE (table_id, name)
    """,
    """
    ALTER TABLE public.tb_database_connections
        ADD CONSTRAINT uq_tb_database_connections_name UNIQUE (name)
    """,
    """
    ALTER TABLE public.tb_database_schemas
        ADD CONSTRAINT uq_tb_database_schemas_connection_id UNIQUE (connection_id, name)
    """,
    """
    ALTER TABLE public.tb_database_tables
        ADD CONSTRAINT uq_tb_database_tables_schema_id UNIQUE (schema_id, name)
    """,
    """
    ALTER TABLE public.tb_indicator_aggregations
        ADD CONSTRAINT uq_tb_indicator_aggregations_table_dictionary_id UNIQUE
            (table_dictionary_id, source_code)
    """,
    """
    ALTER TABLE public.tb_lineage_canvases
        ADD CONSTRAINT uq_tb_lineage_canvases_connection_id UNIQUE (connection_id)
    """,
    """
    ALTER TABLE public.tb_lineage_edges
        ADD CONSTRAINT uq_tb_lineage_edges_source_table_dictionary_id UNIQUE
            (source_table_dictionary_id, target_table_dictionary_id, kind)
    """,
    """
    ALTER TABLE public.tb_table_column_roles
        ADD CONSTRAINT uq_tb_table_column_roles_table_dictionary_id UNIQUE NULLS NOT DISTINCT
            (table_dictionary_id, role, qualifier)
    """,
    """
    ALTER TABLE public.tb_table_dictionaries
        ADD CONSTRAINT uq_tb_table_dictionaries_table_id UNIQUE (table_id)
    """,
    """
    ALTER TABLE public.tb_table_time_grains
        ADD CONSTRAINT uq_tb_table_time_grains_table_dictionary_id UNIQUE NULLS NOT DISTINCT
            (table_dictionary_id, row_kind_value)
    """,
    """
    ALTER TABLE technical.tb_text2sql_chat_checkpoints
        ADD CONSTRAINT pk_tb_text2sql_chat_checkpoints PRIMARY KEY (id)
    """,
    """
    ALTER TABLE technical.tb_text2sql_ingestion_jobs
        ADD CONSTRAINT pk_tb_text2sql_ingestion_jobs PRIMARY KEY (id)
    """,
    """
    CREATE INDEX ix_tb_business_domain_tables_table_dictionary_id ON
        public.tb_business_domain_tables USING btree (table_dictionary_id)
    """,
    """
    CREATE INDEX ix_tb_column_aggregations_column_dictionary_id ON public.tb_column_aggregations
        USING btree (column_dictionary_id)
    """,
    """
    CREATE INDEX ix_tb_column_dictionaries_referenced_column_id ON public.tb_column_dictionaries
        USING btree (referenced_column_id)
    """,
    """
    CREATE INDEX ix_tb_column_synonyms_column_dictionary_id ON public.tb_column_synonyms USING
        btree (column_dictionary_id)
    """,
    """
    CREATE INDEX ix_tb_database_columns_table_id ON public.tb_database_columns USING btree
        (table_id)
    """,
    """
    CREATE INDEX ix_tb_database_schemas_connection_id ON public.tb_database_schemas USING btree
        (connection_id)
    """,
    """
    CREATE INDEX ix_tb_database_tables_schema_id ON public.tb_database_tables USING btree
        (schema_id)
    """,
    """
    CREATE INDEX ix_tb_expert_rule_domains_domain_id ON public.tb_expert_rule_domains USING
        btree (domain_id)
    """,
    """
    CREATE INDEX ix_tb_expert_rule_glossary_links_glossary_revision_id ON
        public.tb_expert_rule_glossary_links USING btree (glossary_revision_id)
    """,
    """
    CREATE INDEX ix_tb_expert_rule_glossary_links_revision_id ON
        public.tb_expert_rule_glossary_links USING btree (revision_id)
    """,
    """
    CREATE INDEX ix_tb_expert_rule_glossary_links_term_id ON
        public.tb_expert_rule_glossary_links USING btree (term_id)
    """,
    """
    CREATE INDEX ix_tb_expert_rule_metric_links_metric_id ON public.tb_expert_rule_metric_links
        USING btree (metric_id)
    """,
    """
    CREATE INDEX ix_tb_expert_rule_metric_links_revision_id ON
        public.tb_expert_rule_metric_links USING btree (revision_id)
    """,
    """
    CREATE INDEX ix_tb_expert_rule_revisions_rule_id ON public.tb_expert_rule_revisions USING
        btree (rule_id)
    """,
    """
    CREATE INDEX ix_tb_expert_rules_connection_id ON public.tb_expert_rules USING btree
        (connection_id)
    """,
    """
    CREATE INDEX ix_tb_expert_rules_table_id ON public.tb_expert_rules USING btree (table_id)
    """,
    """
    CREATE INDEX ix_tb_glossary_links_column_id ON public.tb_glossary_links USING btree
        (column_id)
    """,
    """
    CREATE INDEX ix_tb_glossary_links_metric_id ON public.tb_glossary_links USING btree
        (metric_id)
    """,
    """
    CREATE INDEX ix_tb_glossary_links_revision_id ON public.tb_glossary_links USING btree
        (revision_id)
    """,
    """
    CREATE INDEX ix_tb_glossary_links_table_id ON public.tb_glossary_links USING btree
        (table_id)
    """,
    """
    CREATE INDEX ix_tb_glossary_revisions_term_id ON public.tb_glossary_revisions USING btree
        (term_id)
    """,
    """
    CREATE INDEX ix_tb_glossary_term_domains_domain_id ON public.tb_glossary_term_domains USING
        btree (domain_id)
    """,
    """
    CREATE INDEX ix_tb_glossary_terms_connection_id ON public.tb_glossary_terms USING btree
        (connection_id)
    """,
    """
    CREATE INDEX ix_tb_indicator_aggregations_table_dictionary_id ON
        public.tb_indicator_aggregations USING btree (table_dictionary_id)
    """,
    """
    CREATE INDEX ix_tb_lineage_edges_source_table_dictionary_id ON public.tb_lineage_edges USING
        btree (source_table_dictionary_id)
    """,
    """
    CREATE INDEX ix_tb_lineage_edges_target_table_dictionary_id ON public.tb_lineage_edges USING
        btree (target_table_dictionary_id)
    """,
    """
    CREATE INDEX ix_tb_metric_domains_domain_id ON public.tb_metric_domains USING btree
        (domain_id)
    """,
    """
    CREATE INDEX ix_tb_metrics_table_id ON public.tb_metrics USING btree (table_id)
    """,
    """
    CREATE INDEX ix_tb_table_column_roles_column_id ON public.tb_table_column_roles USING btree
        (column_id)
    """,
    """
    CREATE INDEX ix_tb_table_column_roles_table_dictionary_id ON public.tb_table_column_roles
        USING btree (table_dictionary_id)
    """,
    """
    CREATE INDEX ix_tb_table_dictionaries_indicator_catalog_id ON public.tb_table_dictionaries
        USING btree (indicator_catalog_id)
    """,
    """
    CREATE INDEX ix_tb_table_dictionaries_layer_id ON public.tb_table_dictionaries USING btree
        (layer_id)
    """,
    """
    CREATE INDEX ix_tb_table_time_grains_table_dictionary_id ON public.tb_table_time_grains
        USING btree (table_dictionary_id)
    """,
    """
    CREATE INDEX ix_technical_tb_text2sql_chat_checkpoints_connection_id ON
        technical.tb_text2sql_chat_checkpoints USING btree (connection_id)
    """,
    """
    CREATE INDEX ix_technical_tb_text2sql_chat_checkpoints_expires_at ON
        technical.tb_text2sql_chat_checkpoints USING btree (expires_at)
    """,
    """
    CREATE INDEX ix_technical_tb_text2sql_ingestion_jobs_connection_id ON
        technical.tb_text2sql_ingestion_jobs USING btree (connection_id)
    """,
    """
    CREATE INDEX ix_text2sql_ingestion_jobs_claim ON technical.tb_text2sql_ingestion_jobs USING
        btree (status, run_after)
    """,
    """
    CREATE UNIQUE INDEX uq_text2sql_ingestion_jobs_pending ON
        technical.tb_text2sql_ingestion_jobs USING btree (connection_id, topic) WHERE
        ((status)::text = 'pending'::text)
    """,
    """
    ALTER TABLE public.tb_business_canvases
        ADD CONSTRAINT fk_tb_business_canvases_connection_id_tb_database_connections FOREIGN KEY
            (connection_id) REFERENCES public.tb_database_connections(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_business_domain_tables
        ADD CONSTRAINT fk_tb_business_domain_tables_domain_id_tb_business_domains FOREIGN KEY
            (domain_id) REFERENCES public.tb_business_domains(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_business_domain_tables
        ADD CONSTRAINT fk_tb_business_domain_tables_table_dictionary_id_tb_tab_ce25 FOREIGN KEY
            (table_dictionary_id) REFERENCES public.tb_table_dictionaries(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_column_aggregations
        ADD CONSTRAINT fk_tb_column_aggregations_column_dictionary_id_tb_colum_b5e8 FOREIGN KEY
            (column_dictionary_id) REFERENCES public.tb_column_dictionaries(id) ON DELETE
            CASCADE
    """,
    """
    ALTER TABLE public.tb_column_dictionaries
        ADD CONSTRAINT fk_tb_column_dictionaries_column_id_tb_database_columns FOREIGN KEY
            (column_id) REFERENCES public.tb_database_columns(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_column_dictionaries
        ADD CONSTRAINT fk_tb_column_dictionaries_referenced_column_id_tb_datab_4276 FOREIGN KEY
            (referenced_column_id) REFERENCES public.tb_database_columns(id) ON DELETE SET NULL
    """,
    """
    ALTER TABLE public.tb_column_synonyms
        ADD CONSTRAINT fk_tb_column_synonyms_column_dictionary_id_tb_column_di_13ff FOREIGN KEY
            (column_dictionary_id) REFERENCES public.tb_column_dictionaries(id) ON DELETE
            CASCADE
    """,
    """
    ALTER TABLE public.tb_database_columns
        ADD CONSTRAINT fk_tb_database_columns_table_id_tb_database_tables FOREIGN KEY (table_id)
            REFERENCES public.tb_database_tables(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_database_schemas
        ADD CONSTRAINT fk_tb_database_schemas_connection_id_tb_database_connections FOREIGN KEY
            (connection_id) REFERENCES public.tb_database_connections(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_database_tables
        ADD CONSTRAINT fk_tb_database_tables_schema_id_tb_database_schemas FOREIGN KEY
            (schema_id) REFERENCES public.tb_database_schemas(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_expert_rule_domains
        ADD CONSTRAINT fk_tb_expert_rule_domains_domain_id_tb_business_domains FOREIGN KEY
            (domain_id) REFERENCES public.tb_business_domains(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_expert_rule_domains
        ADD CONSTRAINT fk_tb_expert_rule_domains_rule_id_tb_expert_rules FOREIGN KEY (rule_id)
            REFERENCES public.tb_expert_rules(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_expert_rule_glossary_links
        ADD CONSTRAINT fk_tb_expert_rule_glossary_links_glossary_revision_id_t_6b61 FOREIGN KEY
            (glossary_revision_id) REFERENCES public.tb_glossary_revisions(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_expert_rule_glossary_links
        ADD CONSTRAINT fk_tb_expert_rule_glossary_links_revision_id_tb_expert__9a33 FOREIGN KEY
            (revision_id) REFERENCES public.tb_expert_rule_revisions(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_expert_rule_glossary_links
        ADD CONSTRAINT fk_tb_expert_rule_glossary_links_term_id_tb_glossary_terms FOREIGN KEY
            (term_id) REFERENCES public.tb_glossary_terms(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_expert_rule_metric_links
        ADD CONSTRAINT fk_tb_expert_rule_metric_links_metric_id_tb_metrics FOREIGN KEY
            (metric_id) REFERENCES public.tb_metrics(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_expert_rule_metric_links
        ADD CONSTRAINT fk_tb_expert_rule_metric_links_revision_id_tb_expert_ru_1095 FOREIGN KEY
            (revision_id) REFERENCES public.tb_expert_rule_revisions(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_expert_rule_revisions
        ADD CONSTRAINT fk_tb_expert_rule_revisions_rule_id_tb_expert_rules FOREIGN KEY (rule_id)
            REFERENCES public.tb_expert_rules(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_expert_rules
        ADD CONSTRAINT fk_tb_expert_rules_connection_id_tb_database_connections FOREIGN KEY
            (connection_id) REFERENCES public.tb_database_connections(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_expert_rules
        ADD CONSTRAINT fk_tb_expert_rules_table_id_tb_database_tables FOREIGN KEY (table_id)
            REFERENCES public.tb_database_tables(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_glossary_links
        ADD CONSTRAINT fk_tb_glossary_links_column_id_tb_database_columns FOREIGN KEY
            (column_id) REFERENCES public.tb_database_columns(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_glossary_links
        ADD CONSTRAINT fk_tb_glossary_links_metric_id_tb_metrics FOREIGN KEY (metric_id)
            REFERENCES public.tb_metrics(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_glossary_links
        ADD CONSTRAINT fk_tb_glossary_links_revision_id_tb_glossary_revisions FOREIGN KEY
            (revision_id) REFERENCES public.tb_glossary_revisions(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_glossary_links
        ADD CONSTRAINT fk_tb_glossary_links_table_id_tb_database_tables FOREIGN KEY (table_id)
            REFERENCES public.tb_database_tables(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_glossary_revisions
        ADD CONSTRAINT fk_tb_glossary_revisions_term_id_tb_glossary_terms FOREIGN KEY (term_id)
            REFERENCES public.tb_glossary_terms(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_glossary_term_domains
        ADD CONSTRAINT fk_tb_glossary_term_domains_domain_id_tb_business_domains FOREIGN KEY
            (domain_id) REFERENCES public.tb_business_domains(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_glossary_term_domains
        ADD CONSTRAINT fk_tb_glossary_term_domains_term_id_tb_glossary_terms FOREIGN KEY
            (term_id) REFERENCES public.tb_glossary_terms(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_glossary_terms
        ADD CONSTRAINT fk_tb_glossary_terms_connection_id_tb_database_connections FOREIGN KEY
            (connection_id) REFERENCES public.tb_database_connections(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_indicator_aggregations
        ADD CONSTRAINT fk_tb_indicator_aggregations_table_dictionary_id_tb_tab_fd40 FOREIGN KEY
            (table_dictionary_id) REFERENCES public.tb_table_dictionaries(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_lineage_canvases
        ADD CONSTRAINT fk_tb_lineage_canvases_connection_id_tb_database_connections FOREIGN KEY
            (connection_id) REFERENCES public.tb_database_connections(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_lineage_edges
        ADD CONSTRAINT fk_tb_lineage_edges_source_table_dictionary_id_tb_table_cc93 FOREIGN KEY
            (source_table_dictionary_id) REFERENCES public.tb_table_dictionaries(id) ON DELETE
            CASCADE
    """,
    """
    ALTER TABLE public.tb_lineage_edges
        ADD CONSTRAINT fk_tb_lineage_edges_target_table_dictionary_id_tb_table_0777 FOREIGN KEY
            (target_table_dictionary_id) REFERENCES public.tb_table_dictionaries(id) ON DELETE
            CASCADE
    """,
    """
    ALTER TABLE public.tb_metric_domains
        ADD CONSTRAINT fk_tb_metric_domains_domain_id_tb_business_domains FOREIGN KEY
            (domain_id) REFERENCES public.tb_business_domains(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_metric_domains
        ADD CONSTRAINT fk_tb_metric_domains_metric_id_tb_metrics FOREIGN KEY (metric_id)
            REFERENCES public.tb_metrics(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_metrics
        ADD CONSTRAINT fk_tb_metrics_table_id_tb_database_tables FOREIGN KEY (table_id)
            REFERENCES public.tb_database_tables(id) ON DELETE SET NULL
    """,
    """
    ALTER TABLE public.tb_table_column_roles
        ADD CONSTRAINT fk_tb_table_column_roles_column_id_tb_database_columns FOREIGN KEY
            (column_id) REFERENCES public.tb_database_columns(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_table_column_roles
        ADD CONSTRAINT fk_tb_table_column_roles_table_dictionary_id_tb_table_d_1a3d FOREIGN KEY
            (table_dictionary_id) REFERENCES public.tb_table_dictionaries(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_table_dictionaries
        ADD CONSTRAINT fk_tb_table_dictionaries_indicator_catalog_id_tb_table__a141 FOREIGN KEY
            (indicator_catalog_id) REFERENCES public.tb_table_dictionaries(id) ON DELETE SET
            NULL
    """,
    """
    ALTER TABLE public.tb_table_dictionaries
        ADD CONSTRAINT fk_tb_table_dictionaries_layer_id_tb_data_layers FOREIGN KEY (layer_id)
            REFERENCES public.tb_data_layers(id) ON DELETE SET NULL
    """,
    """
    ALTER TABLE public.tb_table_dictionaries
        ADD CONSTRAINT fk_tb_table_dictionaries_table_id_tb_database_tables FOREIGN KEY
            (table_id) REFERENCES public.tb_database_tables(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE public.tb_table_time_grains
        ADD CONSTRAINT fk_tb_table_time_grains_table_dictionary_id_tb_table_di_6c0e FOREIGN KEY
            (table_dictionary_id) REFERENCES public.tb_table_dictionaries(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE technical.tb_text2sql_chat_checkpoints
        ADD CONSTRAINT fk_tb_text2sql_chat_checkpoints_connection_id_tb_databa_b937 FOREIGN KEY
            (connection_id) REFERENCES public.tb_database_connections(id) ON DELETE CASCADE
    """,
    """
    ALTER TABLE technical.tb_text2sql_ingestion_jobs
        ADD CONSTRAINT fk_tb_text2sql_ingestion_jobs_connection_id_tb_database_4e47 FOREIGN KEY
            (connection_id) REFERENCES public.tb_database_connections(id) ON DELETE CASCADE
    """,
)
ORM_TABLES = (
    "public.tb_business_canvases",
    "public.tb_business_domain_tables",
    "public.tb_business_domains",
    "public.tb_column_aggregations",
    "public.tb_column_dictionaries",
    "public.tb_column_synonyms",
    "public.tb_data_layers",
    "public.tb_database_columns",
    "public.tb_database_connections",
    "public.tb_database_schemas",
    "public.tb_database_tables",
    "public.tb_expert_rule_domains",
    "public.tb_expert_rule_glossary_links",
    "public.tb_expert_rule_metric_links",
    "public.tb_expert_rule_revisions",
    "public.tb_expert_rules",
    "public.tb_glossary_links",
    "public.tb_glossary_revisions",
    "public.tb_glossary_term_domains",
    "public.tb_glossary_terms",
    "public.tb_indicator_aggregations",
    "public.tb_lineage_canvases",
    "public.tb_lineage_edges",
    "public.tb_metric_domains",
    "public.tb_metrics",
    "public.tb_table_column_roles",
    "public.tb_table_dictionaries",
    "public.tb_table_time_grains",
    "technical.tb_text2sql_chat_checkpoints",
    "technical.tb_text2sql_ingestion_jobs",
)

# The read copy of energy's export: tables in analytics, views with energy's names in copilot_ro.
# Role of the queries; analytics_setup sets its password.
ROLE = "analytics_ro"
TOKEN_REGEX = "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
HOME = "home_id = copilot_ro.current_home()"
HOURLY = "copilot_ro.current_detail() = 'hourly'"
SERIES = """bucket timestamptz, series_id uuid, device_id uuid, kind text, avg_w float8,
    min_w float4, max_w float4, last_w float4, n int8, energy_wh float8, covered_minutes int8,
    home_id uuid NOT NULL, PRIMARY KEY (bucket, series_id)"""
# view name -> (base table, its columns). Entity tables are tb_*, the rollups are not (as energy).
TABLES = {
    "home": (
        "tb_home",
        """id uuid PRIMARY KEY, province_code text, home_type text, floor_area_m2 numeric,
        year_built int2, timezone text, tariff_plan_code text, billing_cycle_day int2,
        home_id uuid NOT NULL""",
    ),
    "device": (
        "tb_device",
        """id uuid PRIMARY KEY, device_type_code text, name text, room text, origin text,
        show_on_timeline bool, active_from timestamptz, active_to timestamptz,
        merged_into_id uuid, deleted_at timestamptz, home_id uuid NOT NULL""",
    ),
    "series": (
        "tb_series",
        """series_id uuid PRIMARY KEY, kind text, device_id uuid, metric text, unit text,
        home_id uuid NOT NULL""",
    ),
    "reading_1h": ("reading_1h", SERIES),
    "reading_1d": ("reading_1d", SERIES),
    "device_estimate_1h": ("device_estimate_1h", SERIES),
    "device_estimate_1d": ("device_estimate_1d", SERIES),
    "bill": (
        "tb_bill",
        """id uuid PRIMARY KEY, home_id uuid NOT NULL, period_start date, period_end date,
        version_id uuid, kwh_total numeric, amount_before_vat numeric, vat_amount numeric,
        amount_total numeric, coverage numeric, tariff_straddle bool, status text,
        computed_at timestamptz""",
    ),
    "bill_item": (
        "tb_bill_item",
        """id uuid PRIMARY KEY, bill_id uuid, device_id uuid, label text, kwh numeric,
        share numeric, amount numeric, home_id uuid NOT NULL""",
    ),
    "alert": (
        "tb_alert",
        """id uuid PRIMARY KEY, home_id uuid NOT NULL, device_id uuid, kind text, severity text,
        ts timestamptz, payload jsonb, status text""",
    ),
    "suggestion": (
        "tb_suggestion",
        """id uuid PRIMARY KEY, home_id uuid NOT NULL, device_id uuid, alert_id uuid, kind text,
        title text, body text, expected_kwh numeric, expected_amount numeric, status text,
        created_at timestamptz""",
    ),
    "forecast_snapshot": (
        "tb_forecast_snapshot",
        """id uuid PRIMARY KEY, home_id uuid NOT NULL, generated_at timestamptz,
        horizon_date date, kwh numeric, amount numeric, tier_cross_date date,
        model_version text""",
    ),
}
SERIES_COLUMNS = (
    "bucket, series_id, device_id, kind, avg_w, min_w, max_w, last_w, n, energy_wh, covered_minutes"
)
# A daily reader does not see the day's last sample (today's is the power being drawn now).
DAILY_COLUMNS = SERIES_COLUMNS.replace("last_w", f"CASE WHEN {HOURLY} THEN last_w END AS last_w")
VIEW_COLUMNS = {
    "home": "id, province_code, home_type, floor_area_m2, year_built, timezone, tariff_plan_code, "
    "billing_cycle_day",
    "device": "id, device_type_code, name, room, origin, show_on_timeline, active_from, "
    "active_to, merged_into_id, deleted_at",
    "series": "series_id, kind, device_id, metric, unit",
    "reading_1h": SERIES_COLUMNS,
    "reading_1d": DAILY_COLUMNS,
    "device_estimate_1h": SERIES_COLUMNS,
    "device_estimate_1d": DAILY_COLUMNS,
    "bill": "id, home_id, period_start, period_end, version_id, kwh_total, amount_before_vat, "
    "vat_amount, amount_total, coverage, tariff_straddle, status, computed_at",
    "bill_item": "id, bill_id, device_id, label, kwh, share, amount",
    # Same hour masking as energy's alert view: a daily reader sees the day only.
    "alert": "id, home_id, device_id, kind, severity, "
    f"CASE WHEN {HOURLY} THEN date_trunc('hour', ts, 'Asia/Ho_Chi_Minh') "
    "ELSE date_trunc('day', ts, 'Asia/Ho_Chi_Minh') END AS ts, "
    f"CASE WHEN {HOURLY} THEN payload - 'at' ELSE payload - 'start' - 'at' - "
    "CASE WHEN payload ->> 'signal' = 'odd_hour' THEN 'value' ELSE '' END END AS payload, status",
    "suggestion": "id, home_id, device_id, alert_id, kind, title, body, expected_kwh, "
    "expected_amount, status, created_at",
    "forecast_snapshot": "id, home_id, generated_at, horizon_date, kwh, amount, tier_cross_date, "
    "model_version",
}
# COMMENT on each view: the metadata sync copies it into the data dictionary.
SERIES_COMMENTS = {
    "bucket": "Đầu khoảng thời gian (giờ hoặc ngày, múi giờ Việt Nam).",
    "series_id": "Chuỗi đo; nối với series.series_id để biết là công tơ tổng hay thiết bị.",
    "device_id": "Thiết bị của chuỗi; rỗng với công tơ tổng.",
    "kind": "main là công tơ tổng của cả nhà; device là ước tính của một thiết bị.",
    "avg_w": "Công suất trung bình trong khoảng, W.",
    "min_w": "Công suất nhỏ nhất, W.",
    "max_w": "Công suất lớn nhất, W.",
    "last_w": "Công suất mẫu cuối khoảng, W (rỗng ở mức xem theo ngày).",
    "n": "Số mẫu đo trong khoảng.",
    "energy_wh": "Điện năng trong khoảng, Wh (chia 1000 ra kWh). Tổng cả nhà lấy từ kind = 'main'.",
    "covered_minutes": "Số phút có dữ liệu; phút thiếu tính 0 Wh.",
}
COMMENTS = {
    "home": (
        "Thông tin ngôi nhà đang hỏi: tỉnh, loại nhà, diện tích, biểu giá và ngày chốt kỳ.",
        {
            "billing_cycle_day": "Ngày chốt hóa đơn mỗi tháng.",
            "tariff_plan_code": "Mã biểu giá điện áp dụng.",
        },
    ),
    "device": (
        (
            "Thiết bị của nhà (do NILM tách từ công tơ tổng); thiết bị đã gộp hoặc xóa có"
            " merged_into_id, deleted_at."
        ),
        {
            "device_type_code": "Loại thiết bị (máy lạnh, tủ lạnh...).",
            "origin": "Cách thiết bị được tạo.",
        },
    ),
    "series": (
        "Danh mục chuỗi đo của nhà: kind main là công tơ tổng, device là ước tính một thiết bị.",
        {
            "kind": "main | device.",
            "metric": "Đại lượng đo.",
            "unit": "Đơn vị.",
        },
    ),
    "reading_1h": (
        "Số đo công tơ tổng theo giờ (chỉ khi nhà đặt xem theo giờ).",
        SERIES_COMMENTS,
    ),
    "reading_1d": (
        "Số đo công tơ tổng theo ngày; đây là nguồn điện năng cả nhà.",
        SERIES_COMMENTS,
    ),
    "device_estimate_1h": (
        "Ước tính điện từng thiết bị theo giờ (chỉ khi xem theo giờ).",
        SERIES_COMMENTS,
    ),
    "device_estimate_1d": (
        "Ước tính điện từng thiết bị theo ngày.",
        SERIES_COMMENTS,
    ),
    "bill": (
        "Hóa đơn tiền điện mỗi kỳ của nhà.",
        {
            "kwh_total": "Tổng kWh trong kỳ.",
            "amount_total": "Tiền phải trả sau VAT, VND.",
            "coverage": "Tỉ lệ phút có dữ liệu; dưới 0,95 là hóa đơn chưa đủ.",
            "status": "open | partial | closed.",
        },
    ),
    "bill_item": (
        "Các dòng của hóa đơn: phần điện và tiền của từng thiết bị.",
        {
            "share": "Tỉ lệ trên tổng kWh của kỳ.",
            "label": "Tên dòng.",
        },
    ),
    "alert": (
        "Cảnh báo của nhà; mức xem theo ngày chỉ có ngày, không có giờ.",
        {
            "kind": "Loại cảnh báo.",
            "severity": "Mức độ.",
            "status": "open | acknowledged | resolved.",
        },
    ),
    "suggestion": (
        "Gợi ý tiết kiệm điện kèm số kWh và tiền dự kiến.",
        {
            "status": "proposed | shown | accepted | dismissed | done.",
        },
    ),
    "forecast_snapshot": (
        "Dự báo điện và tiền cuối kỳ tại từng lần tính.",
        {
            "horizon_date": "Ngày cuối kỳ được dự báo.",
            "tier_cross_date": "Ngày dự kiến qua bậc giá cao hơn.",
        },
    ),
}


def _token_function(name: str, column: str, kind: str) -> str:
    return f"""
CREATE FUNCTION copilot_ro.{name}() RETURNS {kind}
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
    SELECT t.{column} FROM analytics.tb_scope_token t
    WHERE t.expires_at > now() AND t.token = (
        SELECT v::uuid FROM (SELECT current_setting('app.copilot_token', true) AS v) x
        WHERE v ~ '{TOKEN_REGEX}')
$$
"""


def _quote(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def upgrade() -> None:
    for schema in ("technical", "analytics", "copilot_ro"):
        op.execute(f"CREATE SCHEMA {schema}")
    for statement in STATEMENTS:
        op.execute(statement)
    op.execute("REVOKE ALL ON SCHEMA analytics, copilot_ro FROM PUBLIC")
    op.execute(
        "CREATE TABLE analytics.tb_scope_token (token uuid PRIMARY KEY DEFAULT gen_random_uuid(), "
        "home_id uuid NOT NULL, detail text NOT NULL CHECK (detail IN ('daily', 'hourly')), "
        "expires_at timestamptz NOT NULL DEFAULT now() + interval '5 minutes')"
    )
    # When each time series was last pulled in full.
    op.execute(
        "CREATE TABLE analytics.tb_sync_state "
        "(dataset text PRIMARY KEY, full_at timestamptz NOT NULL)"
    )
    # The role belongs to the whole cluster: it may already exist.
    op.execute(
        f"DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{ROLE}') THEN "
        f"CREATE ROLE {ROLE} LOGIN; END IF; END $$"
    )
    op.execute(_token_function("current_home", "home_id", "uuid"))
    op.execute(_token_function("current_detail", "detail", "text"))
    functions = "copilot_ro.current_home(), copilot_ro.current_detail()"
    op.execute(f"REVOKE ALL ON FUNCTION {functions} FROM PUBLIC")
    op.execute(f"GRANT USAGE ON SCHEMA copilot_ro TO {ROLE}")
    op.execute(f"GRANT EXECUTE ON FUNCTION {functions} TO {ROLE}")
    for view, (table, columns) in TABLES.items():
        op.execute(f"CREATE TABLE analytics.{table} ({columns})")
        op.execute(f"CREATE INDEX ix_{table}_home ON analytics.{table} (home_id)")
        extra = f" AND {HOURLY}" if view.endswith("_1h") else ""
        op.execute(
            f"CREATE VIEW copilot_ro.{view} WITH (security_barrier = true) AS "
            f"SELECT {VIEW_COLUMNS[view]} FROM analytics.{table} WHERE {HOME}{extra}"
        )
        op.execute(f"GRANT SELECT ON copilot_ro.{view} TO {ROLE}")
    for view, (about, columns) in COMMENTS.items():
        op.execute(f"COMMENT ON VIEW copilot_ro.{view} IS {_quote(about)}")
        for column, meaning in columns.items():
            op.execute(f"COMMENT ON COLUMN copilot_ro.{view}.{column} IS {_quote(meaning)}")


def downgrade() -> None:
    # analytics_ro stays (it belongs to the cluster); its rights go with the schemas.
    op.execute("DROP SCHEMA copilot_ro CASCADE")
    op.execute("DROP SCHEMA analytics CASCADE")
    op.execute("DROP SCHEMA technical CASCADE")
    for table in ORM_TABLES:
        if table.startswith("public."):
            op.execute(f"DROP TABLE {table} CASCADE")
