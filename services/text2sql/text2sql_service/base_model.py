from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base, utcnow
from wattprint_common.base_model import BaseModel as CommonBaseModel

__all__ = ["TECHNICAL_SCHEMA", "Base", "BaseModel", "utcnow"]

TECHNICAL_SCHEMA = "technical"


class UpdatedAtMixin:
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=NOW
    )


class BaseModel(UpdatedAtMixin, CommonBaseModel):
    __abstract__ = True
