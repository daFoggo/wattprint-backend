import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    SmallInteger,
    String,
    Text,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import Base

_UUID_DEFAULT = text("gen_random_uuid()")
_NOW = text("now()")


class Conversation(Base):
    __tablename__ = "ai_conversation"
    __table_args__ = (
        Index("ix_ai_conversation_user_updated", "user_id", "updated_at"),
        {"schema": "ai"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid7, server_default=text("uuidv7()")
    )
    # No ForeignKey to energy's home table: it lives in another database.
    home_id: Mapped[uuid.UUID] = mapped_column(index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(index=True)
    title: Mapped[str | None] = mapped_column(Text)
    pinned: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class Message(Base):
    __tablename__ = "ai_message"
    __table_args__ = (
        CheckConstraint("role IN ('user','assistant','tool','system')", name="role"),
        CheckConstraint("feedback IN ('up', 'down')", name="feedback"),
        {"schema": "ai"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid7, server_default=text("uuidv7()")
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ai.ai_conversation.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text)
    reply: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # the structured assistant Reply
    # An answer's model rounds, tokens (prompt, cached, completion) and cost in USD.
    usage: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    feedback: Mapped[str | None] = mapped_column(String(8))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class ActionRow(Base):
    """One of Wappi's actions (`wattprint_common.actions.Action` in `body`), proposed in an answer
    or by the system; kind and status are columns so pending ones can be queried."""

    __tablename__ = "ai_action"
    __table_args__ = (
        CheckConstraint(
            "status IN ('proposed','executing','succeeded','failed','cancelled','expired',"
            "'undone')",
            name="status",
        ),
        Index("ix_ai_action_message_id", "message_id", "ord"),
        Index(
            "ix_ai_action_pending",
            "created_at",
            postgresql_where=text("status IN ('proposed', 'executing')"),
        ),
        {"schema": "ai"},
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    message_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ai.ai_message.id", ondelete="CASCADE")
    )
    ord: Mapped[int] = mapped_column(SmallInteger)  # its place among the answer's actions
    kind: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    body: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class Speech(Base):
    """An answer read aloud, kept so that hearing it again is not voiced (and paid) again."""

    __tablename__ = "ai_speech"
    __table_args__ = {"schema": "ai"}

    message_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ai.ai_message.id", ondelete="CASCADE"), primary_key=True
    )
    lang: Mapped[str] = mapped_column(String(2), primary_key=True)
    voice: Mapped[str] = mapped_column(String(64), primary_key=True)  # model/voice it was read in
    audio: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class ToolCall(Base):
    __tablename__ = "ai_tool_call"
    __table_args__ = {"schema": "ai"}

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid7, server_default=text("uuidv7()")
    )
    message_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ai.ai_message.id", ondelete="CASCADE"), index=True
    )
    tool: Mapped[str] = mapped_column(Text)
    input: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default=text("'{}'::jsonb")
    )
    sql_text: Mapped[str | None] = mapped_column(Text)
    unit: Mapped[str | None] = mapped_column(Text)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    ok: Mapped[bool] = mapped_column(Boolean)
