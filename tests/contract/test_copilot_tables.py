"""Copilot's models keep their foreign keys inside copilot (its tables live in its own database)."""

from copilot_service.models import Chunk, Conversation, Document, Message, Speech, ToolCall

MODELS = (Conversation, Message, ToolCall, Speech, Document, Chunk)


def test_the_models_resolve_their_foreign_keys():
    for model in MODELS:
        for fk in model.__table__.foreign_keys:
            assert fk.column is not None  # a key to a table outside copilot would raise here
