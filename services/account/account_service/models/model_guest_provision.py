import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Text, text
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base, IdMixin, utcnow

STATES = ("PROVISIONING", "ACTIVE", "ORPHAN", "EXPIRING")


class GuestProvision(IdMixin, Base):
    """One guest demo account between account and Keycloak (docs/system/architecture/target.md,
    7.3).
    The username (the guest e-mail) is written before Keycloak is called; the sub comes after."""

    __tablename__ = "tb_guest_provision"
    __table_args__ = (
        CheckConstraint("state IN (" + ",".join(f"'{s}'" for s in STATES) + ")", name="state"),
        {"schema": "public"},
    )

    username: Mapped[str] = mapped_column(Text, unique=True)
    sub: Mapped[str | None] = mapped_column(Text)
    # No ForeignKey: the row outlives the user it removes.
    user_id: Mapped[uuid.UUID | None]
    state: Mapped[str] = mapped_column(Text, default="PROVISIONING")
    attempts: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    next_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=NOW
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=NOW
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=NOW
    )
