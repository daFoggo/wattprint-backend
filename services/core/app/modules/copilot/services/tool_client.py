"""The 15 energy tools over HTTP: POST /internal/tools/{name} on energy (spec M4, R3/R4)."""

import logging
import time
from typing import Any

from pydantic import TypeAdapter
from wattprint_common.exceptions import AppError
from wattprint_common.http import ServiceClient

from app.config import settings

# To-do 4.2a: the widget schemas come from the tools module's api.py until copilot has its own copy.
from app.modules.tools.api import WRITES, Ctx, Outcome, Widget

log = logging.getLogger("copilot.tool_client")
WIDGETS = TypeAdapter(list[Widget])
UNAVAILABLE = "this tool is unavailable; answer without it"
READ_ONLY = "this is a read-only demo home: say alerts cannot be saved here"

_made: dict[str, ServiceClient] = {}
_transport = None  # tests put an ASGITransport here (and empty _made)


def energy() -> ServiceClient:
    if "energy" not in _made:
        _made["energy"] = ServiceClient(
            "energy",
            settings.energy_url,
            headers={"X-Service-Key": settings.internal_service_key},
            connect_s=1,
            total_s=30,
            retries=1,  # only a write with its Idempotency-Key is repeated
            transport=_transport,
        )
    return _made["energy"]


def reset() -> None:
    _made.clear()


async def call(
    ctx: Ctx, name: str, args: dict[str, Any], key: str | None = None
) -> tuple[Outcome, bool, int]:
    """(outcome, ok, ms) like the in-process run_tool; `key` = <reply_id>:<round>:<index>."""
    if ctx.read_only and name in WRITES:
        return Outcome({"error": READ_ONLY}, name), False, 0
    started = time.monotonic()
    body = {
        "home_id": str(ctx.home_id),
        "user_id": str(ctx.user_id) if ctx.user_id else None,
        "lang": ctx.lang,
        "detail": ctx.detail,
        "read_only": ctx.read_only,
        "question": ctx.question,
        "args": args,
    }
    try:
        r = await energy().request(
            "POST",
            f"/internal/tools/{name}",
            json=body,
            idempotency_key=key if name in WRITES else None,
        )
    except AppError as e:  # down, slow or its breaker open: the chat answers without the tool
        log.warning("energy tool %s unavailable: %s", name, e.message)
        return Outcome({"error": UNAVAILABLE}, name), False, _since(started)
    if r.status_code != 200:
        log.error("energy tool %s answered %s", name, r.status_code)
        return Outcome({"error": f"invalid call: energy answered {r.status_code}"}, name), False, 0
    d = r.json()
    outcome = Outcome(
        data=d["data"],
        detail=d["detail"],
        tier=d["tier"],
        sources=d["sources"],
        widgets=WIDGETS.validate_python(d["widgets"]),
        links=d["links"],
        sql=d["sql"],
    )
    return outcome, d["ok"], d["ms"]


def _since(started: float) -> int:
    return int((time.monotonic() - started) * 1000)
