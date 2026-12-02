"""Copilot's models match the migrated tables (the Alembic tree stays in services/core until M5.1,
and core's own model/migration tests no longer see these tables)."""

from sqlalchemy import text

from app.database import SessionLocal
from copilot_service.models import Chunk, Conversation, Document, Message, Speech, ToolCall

MODELS = (Conversation, Message, ToolCall, Speech, Document, Chunk)


async def test_columns_and_indexes_of_copilot_models_exist_in_the_database():
    async with SessionLocal() as s:
        for model in MODELS:
            t = model.__table__
            cols = set(
                await s.scalars(
                    text(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = :s AND table_name = :t"
                    ),
                    {"s": t.schema, "t": t.name},
                )
            )
            assert {c.name for c in t.columns} == cols, t.fullname
            indexes = set(
                await s.scalars(
                    text(
                        "SELECT indexname FROM pg_indexes WHERE schemaname = :s AND tablename = :t"
                    ),
                    {"s": t.schema, "t": t.name},
                )
            )
            if t.schema == "public":  # as core's test: the ai schema's names were never compared
                assert {i.name for i in t.indexes} <= indexes, t.fullname


def test_the_models_resolve_their_foreign_keys():
    for model in MODELS:
        for fk in model.__table__.foreign_keys:
            assert fk.column is not None  # a key to a table outside copilot would raise here
