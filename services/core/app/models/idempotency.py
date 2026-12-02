from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base


class Idempotency(Base):
    """An erase or tool-write call already served, by its Idempotency-Key.
    Written by app.common.erase (plain SQL); declared so the schema matches the migration."""

    __tablename__ = "tb_idempotency"
    __table_args__ = (
        CheckConstraint("status IN ('running', 'done', 'failed')", name="status"),
        {"schema": "public"},
    )

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    scope: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped[dict | None] = mapped_column(JSONB)  # a tool write's answer, replayed on repeat
