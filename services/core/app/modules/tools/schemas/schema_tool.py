import uuid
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
    dry_run: bool = False  # check a write and answer what it would do; save nothing
    sql: str | None = None  # a custom watch's propose-time query: confirm skips text2sql
    discard: bool = False  # undo of start_plan: stop_plan deletes a plan with no frozen day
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
