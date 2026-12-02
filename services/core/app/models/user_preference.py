import uuid
from datetime import datetime

from sqlalchemy import DateTime, false
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base, utcnow


class UserPreference(Base):
    # table dropped at M5.4. No query reads it: the live copy of these choices is the
    # notification service's (tb_preference). user_id has no ForeignKey here (the user
    # table is the account service's); the database keeps its constraint.
    __tablename__ = "tb_user_preference"
    __table_args__ = {"schema": "public"}

    user_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    # Off until chosen, like the email consent they also need (R3.3).
    notify_anomaly: Mapped[bool] = mapped_column(default=False, server_default=false())
    notify_tier: Mapped[bool] = mapped_column(default=False, server_default=false())
    weekly_summary: Mapped[bool] = mapped_column(default=False, server_default="false")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=NOW
    )
