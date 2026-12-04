import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, Text, text
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base, IdMixin, utcnow

STATES = (
    "REQUESTED",
    "ENERGY_ERASED",
    "COPILOT_ERASED",
    "NOTIFICATION_ERASED",
    "IDENTITY_DELETED",
    "DONE",
    "COMPENSATED",
)
OPEN = "state NOT IN ('DONE','COMPENSATED')"
TERMINAL = ("DONE", "COMPENSATED")


class DeletionSaga(IdMixin, Base):
    """One account deletion (docs/system/architecture/target.md, section 7.2); its id is the
    saga_id."""

    __tablename__ = "tb_deletion_saga"
    __table_args__ = (
        CheckConstraint("state IN (" + ",".join(f"'{s}'" for s in STATES) + ")", name="state"),
        Index("ux_tb_deletion_saga_open", "user_id", unique=True, postgresql_where=text(OPEN)),
        {"schema": "public"},
    )

    # No ForeignKey: the row outlives the user it deletes.
    user_id: Mapped[uuid.UUID]
    home_id: Mapped[uuid.UUID | None]
    owner_alone: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    state: Mapped[str] = mapped_column(Text, default="REQUESTED")
    attempts: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    next_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=NOW
    )
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=NOW
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=NOW
    )
