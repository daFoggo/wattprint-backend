import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base


class HomeMember(Base):
    __tablename__ = "tb_home_member"
    __table_args__ = (
        CheckConstraint("role IN ('owner','member','viewer')", name="role"),
        CheckConstraint("detail IN ('full','daily')", name="detail"),
        UniqueConstraint("user_id"),  # one account, one home
        {"schema": "public"},
    )

    # No ForeignKey to energy's home table: the database keeps its constraint until M5.3.
    home_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("public.tb_users.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(16), default="member", server_default="member")
    # 'daily': nothing finer than a day, on the pages and from Wappi
    detail: Mapped[str] = mapped_column(String(8), default="full", server_default="full")
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)
