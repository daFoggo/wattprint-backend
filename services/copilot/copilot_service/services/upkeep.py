"""Copilot's daily cleanup (it was part of core's insight upkeep job and cleanup list)."""

import asyncio
import logging

from sqlalchemy import text
from wattprint_common import outbound

from copilot_service.database import SessionLocal
from copilot_service.settings import settings

from .voice import prune_speech

log = logging.getLogger("copilot.upkeep")
# Tool calls by age (privacy spec R1.2); only when settings.retention_tiers, as in core.
TOOL_CALLS = (
    "DELETE FROM ai.ai_tool_call t USING ai.ai_message m "
    "WHERE m.id = t.message_id AND m.created_at < now() - interval '30 days'"
)


async def upkeep() -> None:
    """Old speech and outbound log rows out; old tool calls out when retention_tiers is on."""
    await outbound.prune()  # the privacy page promises 90 days
    async with SessionLocal() as s, s.begin():
        await prune_speech(s)
        if settings.retention_tiers:
            await s.execute(text(TOOL_CALLS))


async def loop() -> None:
    # shortcut: one run per process start and then every upkeep_every_s; with several copilot
    # processes each runs it (deletes are idempotent), add a lock when that costs anything.
    while True:
        try:
            await upkeep()
        except Exception:
            log.exception("copilot upkeep failed")
        await asyncio.sleep(settings.upkeep_every_s)
