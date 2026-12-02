import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, Text, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import Base

_NOW = text("now()")


class Suggestion(Base):
    __tablename__ = "tb_suggestion"
    __table_args__ = (
        CheckConstraint(
            "status IN ('proposed','shown','accepted','dismissed','done')", name="status"
        ),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid7, server_default=text("uuidv7()")
    )
    home_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("public.tb_home.id", ondelete="CASCADE"), index=True
    )
    device_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("public.tb_device.id", ondelete="SET NULL"), index=True
    )
    alert_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("public.tb_alert.id", ondelete="SET NULL"), index=True
    )
    kind: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    expected_kwh: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    expected_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(16), default="proposed", server_default="proposed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class SuggestionFeedback(Base):
    __tablename__ = "tb_suggestion_feedback"
    __table_args__ = (
        CheckConstraint("action IN ('accept','ignore','done','dislike')", name="action"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid7, server_default=text("uuidv7()")
    )
    suggestion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("public.tb_suggestion.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(index=True)
    action: Mapped[str] = mapped_column(String(16))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)
    note: Mapped[str | None] = mapped_column(Text)


class SavingsMeasure(Base):
    __tablename__ = "tb_savings_measure"
    __table_args__ = {"schema": "public"}

    suggestion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("public.tb_suggestion.id", ondelete="CASCADE"), primary_key=True
    )
    baseline_kwh: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    actual_kwh: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    weather_adjusted_kwh: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    method: Mapped[str] = mapped_column(Text, default="M&V", server_default="M&V")
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
