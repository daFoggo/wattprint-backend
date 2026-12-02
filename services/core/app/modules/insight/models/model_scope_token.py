import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column
from wattprint_common.base_model import Base

_UUID_DEFAULT = text("gen_random_uuid()")
_NOW = text("now()")


class ScopeToken(Base):
    """Opaque short-lived token naming the one home a Copilot session may read.

    Issued and pruned by wattprint_app; the Copilot role cannot read this table and resolves
    a token only through copilot_ro.current_home().
    """

    __tablename__ = "tb_scope_token"
    __table_args__ = (
        CheckConstraint("detail IN ('daily','hourly')", name="detail"),
        {"schema": "public"},
    )

    token: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, server_default=_UUID_DEFAULT
    )
    home_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("public.tb_home.id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        index=True,
        server_default=text("now() + interval '5 minutes'"),
    )
    # 'daily' tokens see no hourly view (copilot_ro.current_detail()).
    detail: Mapped[str] = mapped_column(String(8), default="daily", server_default="daily")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)
