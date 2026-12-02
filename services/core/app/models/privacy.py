import uuid
from datetime import datetime

from sqlalchemy import (
    ARRAY,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base

# Written through wattprint_common.outbound (plain SQL); declared here so the schema, its indexes
# included, matches the migration. (tb_consent is the account service's: services/account.)


class OutboundLog(Base):
    __tablename__ = "tb_outbound_log"
    __table_args__ = (
        Index("ix_tb_outbound_log_user_created", "user_id", "created_at"),
        Index("ix_tb_outbound_log_home_created", "home_id", "created_at"),
        Index("ix_tb_outbound_log_created", "created_at"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid7, server_default=text("uuidv7()")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)
    user_id: Mapped[uuid.UUID | None]  # tb_users is the account service's: no ForeignKey here
    home_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("public.tb_home.id", ondelete="CASCADE")
    )
    party: Mapped[str] = mapped_column(String(32))
    purpose: Mapped[str] = mapped_column(String(32))
    data: Mapped[list[str]] = mapped_column(ARRAY(Text))
    detail: Mapped[str | None] = mapped_column(String(16))
