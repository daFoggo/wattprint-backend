"""What every tool call shares: its context, its outcome and the specs the model is shown.

The 15 energy tools run in energy (`POST /internal/tools/{name}`); only their specs are copied here
(energy_tool_specs.json, equal to energy's registry: tests/contract/test_tool_specs.py).
"""

import json
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.actions import KINDS

from copilot_service.schemas.schema_widget import Widget

TIERS = ("measured", "document", "estimated", "inferred")  # most to least certain
MAX_ROWS_TO_LLM = 30
ENERGY_SPECS: list[dict] = json.loads(
    (Path(__file__).parents[1] / "energy_tool_specs.json").read_text(encoding="utf-8")
)
# Energy tools that write (the contract's tier 2): keyed, never for a read-only demo viewer.
WRITES = {s["function"]["name"] for s in ENERGY_SPECS} & {
    k for k, v in KINDS.items() if v.tier == 2
}


@dataclass
class Ctx:
    session: AsyncSession
    home_id: uuid.UUID
    now: datetime
    lang: str
    # A long tool's progress, shown as steps while it runs: report(label, detail).
    report: Callable[[str, str], None] = lambda label, detail: None
    user_id: uuid.UUID | None = None  # who asks: a watch is theirs
    question: str = ""
    read_only: bool = False  # a demo viewer: the tools in WRITES answer an error instead
    detail: str = "daily"  # how fine the numbers sent to the model may be: 'daily' or 'hourly'
    role: str | None = None  # the member's role in the home, as the gateway named it


@dataclass
class Outcome:
    """A tool's result: `data` goes to the model; the rest builds the reply, never the model."""

    data: Any
    detail: str  # the trace's line under the step
    tier: str = "measured"
    sources: list[str] = field(default_factory=list)
    widgets: list[Widget] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    sql: str | None = None


Tool = Callable[..., Awaitable[Outcome]]


def vi(ctx: Ctx, vi: str, en: str) -> str:
    return vi if ctx.lang == "vi" else en


def fn_spec(name: str, description: str, properties: dict | None = None, required=()) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties or {},
                "required": list(required),
                "additionalProperties": False,
            },
        },
    }
