import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, Text, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import utcnow

from ..database import Base

NOW = text("now()")


class DeviceToken(Base):
    """One FCM registration token for a user's mobile device."""

    __tablename__ = "tb_device_token"
    __table_args__ = (
        CheckConstraint("platform IN ('android')", name="platform"),
        Index("ix_tb_device_token_user_id", "user_id"),
    )

    token: Mapped[str] = mapped_column(Text, primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    platform: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=NOW
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=NOW
    )
