import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import NOW, Base, IdMixin


class AccountAudit(IdMixin, Base):
    __tablename__ = "tb_account_audit"
    __table_args__ = ({"schema": "public"},)

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("public.tb_users.id", ondelete="CASCADE")
    )
    action: Mapped[str] = mapped_column(Text)
    ip: Mapped[str] = mapped_column(Text, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)
