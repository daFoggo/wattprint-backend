import uuid

from fastapi import APIRouter
from sqlalchemy import text

from ..database import DbSession
from ..dependencies import ServiceCaller

router = APIRouter(prefix="/internal", tags=["internal"], include_in_schema=False)


@router.get("/outbound", dependencies=[ServiceCaller])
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
