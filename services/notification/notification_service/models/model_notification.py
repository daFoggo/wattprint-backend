import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import utcnow

from ..database import Base

NOW = text("now()")


class Notification(Base):
    """One message to send (or sent): a row per target, and a child row per recipient."""

    __tablename__ = "tb_notification"
    __table_args__ = (
        CheckConstraint("channel IN ('email','telegram','push')", name="channel"),
        CheckConstraint("status IN ('PENDING','SENDING','SENT','DEAD','SKIPPED')", name="status"),
        CheckConstraint(
            "nav_target IS NULL OR nav_target IN ('alerts','bill','plan','stats','wappi')",
            name="nav_target",
        ),
        Index(
            "uq_tb_notification_target_kind_ref",
            "target",
            "channel",
            "kind",
            "ref",
            unique=True,
            postgresql_where=text("parent_id IS NULL"),
        ),
        Index(
            "uq_tb_notification_user_kind_ref",
            "user_id",
            "channel",
            "kind",
            "ref",
            unique=True,
            postgresql_where=text("user_id IS NOT NULL"),
        ),
        Index("ix_tb_notification_status_next_attempt_at", "status", "next_attempt_at"),
        Index(
            "ix_tb_notification_user_created",
            "user_id",
            "created_at",
            postgresql_where=text("user_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid7, server_default=text("uuidv7()")
    )
    kind: Mapped[str] = mapped_column(Text)
    channel: Mapped[str] = mapped_column(Text)
    target: Mapped[str] = mapped_column(Text)
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    ref: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict, server_default=text("'{}'"))
    title: Mapped[str] = mapped_column(Text, default="", server_default="")
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    nav_target: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, default="PENDING", server_default="PENDING")
    attempts: Mapped[int] = mapped_column(default=0, server_default="0")
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=NOW
    )
    lease_token: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("tb_notification.id", ondelete="CASCADE")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=NOW
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
