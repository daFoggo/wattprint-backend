import uuid
from datetime import datetime

from sqlalchemy import DateTime, Index, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base


class ErasedHome(Base):
    """A home (or its readings before `before`) that an erase removed; null `before` is all of it.
    No foreign key: the home is gone."""

    __tablename__ = "tb_erased_home"
    __table_args__ = (
        Index(
            "ux_tb_erased_home_whole",
            "home_id",
            unique=True,
            postgresql_where=text("before IS NULL"),
        ),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid7, server_default=text("uuidv7()")
    )
    home_id: Mapped[uuid.UUID]
    before: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    erased_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)
