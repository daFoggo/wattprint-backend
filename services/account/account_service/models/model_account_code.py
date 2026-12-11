import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base, IdMixin

PURPOSES = (
    "password",
    "email",
    "unlink_google",
    "totp_off",
    "delete",
    "step_up:password",
    "step_up:email",
    "step_up:unlink_google",
    "step_up:totp_off",
    "step_up:delete",
    "email_change",
)


class AccountCode(IdMixin, Base):
    __tablename__ = "tb_account_codes"
    __table_args__ = (
        CheckConstraint(
            f"purpose IN ({', '.join(repr(p) for p in PURPOSES)})",
            name="purpose",
        ),
        Index("ix_tb_account_codes_user_purpose", "user_id", "purpose", "created_at"),
        {"schema": "public"},
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("public.tb_users.id", ondelete="CASCADE")
    )
    purpose: Mapped[str] = mapped_column(Text)
    target: Mapped[str | None] = mapped_column(Text, default=None)
    code_hash: Mapped[str] = mapped_column(String(128))
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)
