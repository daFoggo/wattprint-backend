from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Uuid
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base, utcnow
from wattprint_common.base_model import BaseModel as CommonBaseModel

__all__ = ["TECHNICAL_SCHEMA", "AuditedModel", "Base", "BaseModel", "utcnow"]

TECHNICAL_SCHEMA = "technical"


class UpdatedAtMixin:
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=NOW
    )


class BaseModel(UpdatedAtMixin, CommonBaseModel):
    __abstract__ = True


class AuditedModel(BaseModel):
    __abstract__ = True

    created_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    updated_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
