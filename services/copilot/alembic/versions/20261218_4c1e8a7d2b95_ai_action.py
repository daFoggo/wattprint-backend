"""Wappi's actions get their own table (docs/work/2026-12-18-wappi-phase3/plan.md P1, P2).

Each element of an answer's `reply.actions[]` becomes a row (ord: its position) and leaves the
reply; downgrade puts them back in order. kind and status are columns so pending proposals can be
queried; body is the whole contract `Action`.

Revision ID: 4c1e8a7d2b95
Revises: 9d5f3b82c4e7
"""

from alembic import op

revision = "4c1e8a7d2b95"
down_revision = "9d5f3b82c4e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """CREATE TABLE ai.ai_action (
        id uuid NOT NULL, message_id uuid NOT NULL, ord smallint NOT NULL,
        kind text NOT NULL, status text NOT NULL, body jsonb NOT NULL,
        created_at timestamptz DEFAULT now() NOT NULL,
        updated_at timestamptz DEFAULT now() NOT NULL,
        CONSTRAINT pk_ai_action PRIMARY KEY (id),
        CONSTRAINT fk_ai_action_message_id_ai_message FOREIGN KEY (message_id)
            REFERENCES ai.ai_message (id) ON DELETE CASCADE,
        CONSTRAINT ck_ai_action_status CHECK (status IN
            ('proposed','executing','succeeded','failed','cancelled','expired','undone')))"""
    )
    op.execute("CREATE INDEX ix_ai_action_message_id ON ai.ai_action (message_id, ord)")
    op.execute(
        "CREATE INDEX ix_ai_action_pending ON ai.ai_action (created_at) "
        "WHERE status IN ('proposed', 'executing')"
    )
    op.execute(
        """INSERT INTO ai.ai_action (id, message_id, ord, kind, status, body)
        SELECT (a.elem->>'id')::uuid, m.id, (a.pos - 1)::smallint, a.elem->>'kind',
               a.elem->>'status', a.elem
        FROM ai.ai_message m,
             jsonb_array_elements(m.reply->'actions') WITH ORDINALITY AS a(elem, pos)
        WHERE jsonb_typeof(m.reply->'actions') = 'array'"""
    )
    op.execute("UPDATE ai.ai_message SET reply = reply - 'actions' WHERE reply ? 'actions'")


def downgrade() -> None:
    op.execute(
        """UPDATE ai.ai_message m SET reply = m.reply || jsonb_build_object('actions', a.list)
        FROM (SELECT message_id, jsonb_agg(body ORDER BY ord) AS list
              FROM ai.ai_action GROUP BY message_id) a
        WHERE a.message_id = m.id"""
    )
    op.execute("DROP TABLE ai.ai_action")
