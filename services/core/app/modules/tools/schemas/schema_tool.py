import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from .schema_widget import Widget


class ToolIn(BaseModel):
    """What copilot sends for one tool call (the asking home and user are its own claim)."""

    home_id: uuid.UUID
    user_id: uuid.UUID | None = None
    lang: Literal["vi", "en"] = "vi"
    detail: Literal["daily", "hourly"] = "daily"
    read_only: bool = False
    question: str = ""
    args: dict[str, Any] = Field(default_factory=dict)


class ToolOut(BaseModel):
    ok: bool
    ms: int
    data: Any
    detail: str
    tier: str
    sources: list[str]
    widgets: list[Widget]
    links: list[str]
    sql: str | None


class ScopeIn(BaseModel):
    home_id: uuid.UUID
    detail: Literal["daily", "hourly"] = "daily"


class ScopeOut(BaseModel):
    token: uuid.UUID
    expires_at: datetime
