"""The 15 energy tools over HTTP: POST /internal/tools/{name} on energy (spec M4, R3/R4)."""

import logging
import time
from typing import Any

from pydantic import TypeAdapter
from wattprint_common.exceptions import AppError
from wattprint_common.http import ServiceClient

from copilot_service.schemas.schema_widget import Widget
from copilot_service.settings import settings

from .toolkit import WRITES, Ctx, Outcome

log = logging.getLogger("copilot.tool_client")
WIDGETS = TypeAdapter(list[Widget])
UNAVAILABLE = "this tool is unavailable; answer without it"
BUSY = "the first attempt is still saving; do not repeat it, tell the user to check in a moment"
WRITE_TOTAL_S = 130  # a custom watch asks text2sql inside energy (up to 120 s)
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
            total_s=WRITE_TOTAL_S if name in WRITES else None,
        )
    except AppError as e:  # down, slow or its breaker open: the chat answers without the tool
        log.warning("energy tool %s unavailable: %s", name, e.message)
        return Outcome({"error": UNAVAILABLE}, name), False, _since(started)
    if r.status_code == 409 and name in WRITES:  # the same key is still running in energy
        return Outcome({"error": BUSY}, name), False, _since(started)
    if r.status_code != 200:
        log.error("energy tool %s answered %s", name, r.status_code)
        error = f"invalid call: energy answered {r.status_code}"
        return Outcome({"error": error}, name), False, _since(started)
    try:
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
        ok, ms = d["ok"], d["ms"]
    except (ValueError, KeyError, TypeError) as e:  # ValidationError is a ValueError
        log.error("energy tool %s answered an unreadable result: %s", name, e)
        return Outcome({"error": UNAVAILABLE}, name), False, _since(started)
    return outcome, ok, ms


async def scope_token(ctx: Ctx) -> str | None:
    """A 5-minute text2sql scope token for the asking home from energy, None when it is down."""
    try:
        r = await energy().request(
            "POST",
            "/internal/tools/query_data/scope",
            json={"home_id": str(ctx.home_id), "detail": ctx.detail},
        )
    except AppError as e:
        log.warning("energy scope token unavailable: %s", e.message)
        return None
    if r.status_code != 200:
        log.error("energy scope token answered %s", r.status_code)
        return None
    return r.json()["token"]


def _since(started: float) -> int:
    return int((time.monotonic() - started) * 1000)
