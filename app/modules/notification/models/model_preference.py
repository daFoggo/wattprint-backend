import uuid
from datetime import datetime

from sqlalchemy import DateTime, false, text
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import utcnow

from ..database import Base


class Preference(Base):
    """One row per account that saved a choice. No foreign key: accounts live in another service."""

    __tablename__ = "tb_preference"

    user_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    # Off until chosen, like the email consent they also need (R3.3).
    notify_anomaly: Mapped[bool] = mapped_column(default=False, server_default=false())
    notify_tier: Mapped[bool] = mapped_column(default=False, server_default=false())
    weekly_summary: Mapped[bool] = mapped_column(default=False, server_default=false())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=text("now()")
    )
