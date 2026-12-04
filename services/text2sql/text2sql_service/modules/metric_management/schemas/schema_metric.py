from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from text2sql_service.modules.business_model.schemas.schema_business_model import DomainRef


class MetricIn(BaseModel):
    table_id: UUID
    name: str = Field(min_length=1, max_length=255)
    expression: str = Field(min_length=1, max_length=10000)
    label: str | None = Field(default=None, max_length=255)
    description: str | None = None
    format: str | None = Field(default=None, max_length=128)
    currency: str | None = Field(default=None, max_length=16)
    metric_type: str | None = Field(default=None, max_length=64)
    warning_text: str | None = None
    business_domain_ids: list[UUID] = Field(default_factory=list, max_length=50)


class MetricPatch(BaseModel):
    table_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=255)
    expression: str | None = Field(default=None, min_length=1, max_length=10000)
    label: str | None = Field(default=None, max_length=255)
    description: str | None = None
    format: str | None = Field(default=None, max_length=128)
    currency: str | None = Field(default=None, max_length=16)
    metric_type: str | None = Field(default=None, max_length=64)
    warning_text: str | None = None
    business_domain_ids: list[UUID] | None = Field(default=None, max_length=50)


class MetricOut(BaseModel):
    id: UUID
    name: str
    label: str | None
    expression: str
    description: str | None
    format: str | None
    currency: str | None
    metric_type: str | None
    warning_text: str | None
    is_active: bool
    table_id: UUID | None
    business_domains: list[DomainRef]
    created_at: datetime
    updated_at: datetime
