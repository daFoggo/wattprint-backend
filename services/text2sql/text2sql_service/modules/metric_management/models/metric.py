from uuid import UUID

from sqlalchemy import (
    Boolean,
    Column,
    ForeignKey,
    String,
    Table,
    Text,
    Uuid,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from text2sql_service.common.base_model import AuditedModel, Base


class Metric(AuditedModel):
    __tablename__ = "metrics"
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    label: Mapped[str | None] = mapped_column(String(255))
    expression: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    format: Mapped[str | None] = mapped_column(String(128))
    currency: Mapped[str | None] = mapped_column(String(16))
    metric_type: Mapped[str | None] = mapped_column(String(64))
    warning_text: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true()
    )
    table_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("database_tables.id", ondelete="SET NULL"),
        index=True,
    )

metric_domains = Table(
    "metric_domains",
    Base.metadata,
    Column(
        "metric_id",
        Uuid(as_uuid=True),
        ForeignKey("metrics.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "domain_id",
        Uuid(as_uuid=True),
        ForeignKey("business_domains.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    ),
)
