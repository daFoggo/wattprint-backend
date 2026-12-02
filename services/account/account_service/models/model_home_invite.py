import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import Base, IdMixin


class HomeInvite(IdMixin, Base):
    __tablename__ = "tb_home_invite"
    __table_args__ = (
        CheckConstraint("role IN ('owner','member')", name="role"),
        {"schema": "public"},
    )

    # No ForeignKey to energy's home table: the database keeps its constraint until M5.3.
    home_id: Mapped[uuid.UUID] = mapped_column(index=True)
    code_hash: Mapped[str] = mapped_column(String(128), unique=True)
    role: Mapped[str] = mapped_column(String(16), default="member", server_default="member")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("public.tb_users.id"), index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
