import uuid
from typing import Annotated

from fastapi import APIRouter, Header
from sqlalchemy import text
from wattprint_common.identity import require_service_key

from ..database import DbSession

router = APIRouter(prefix="/internal", tags=["internal"], include_in_schema=False)


@router.get("/outbound", dependencies=[require_service_key])
async def outbound(user_id: uuid.UUID, db: DbSession) -> list[dict]:
    """What this service sent out for one user in the last 30 days (account merges the lists)."""
    rows = await db.execute(
        text(
            "SELECT created_at, party, purpose, data, detail FROM tb_outbound_log "
            "WHERE user_id = :u AND created_at > now() - make_interval(days => 30) "
            "ORDER BY created_at DESC LIMIT 5000"
        ),
        {"u": user_id},
    )
    return [dict(r._mapping) for r in rows]


@router.post("/users/{user_id}/erase", dependencies=[require_service_key])
async def erase_user(
    user_id: uuid.UUID,
    db: DbSession,
    idempotency_key: Annotated[str | None, Header()] = None,  # a repeat deletes nothing more
) -> dict:
    """Account deletion: this user's choices, messages and outbound log. Nothing to delete is 200.
    Temporary until the M3.3 saga calls erase on every service."""
    for table in ("tb_notification", "tb_preference", "tb_outbound_log"):
        await db.execute(text(f"DELETE FROM {table} WHERE user_id = :u"), {"u": user_id})  # noqa: S608
    await db.commit()
    return {"erased": True}
