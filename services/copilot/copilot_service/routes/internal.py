import logging
import uuid

from fastapi import APIRouter, Response
from sqlalchemy import text
from wattprint_common import outbound
from wattprint_common.identity import require_service_key

from copilot_service.database import DbSession
from copilot_service.idempotency import EraseBody, IdempotencyKey, begin, finish

from ..services import delete_all_conversations

log = logging.getLogger("copilot.erase")

router = APIRouter(
    prefix="/internal",
    tags=["internal"],
    include_in_schema=False,
    dependencies=[require_service_key],
)


@router.get("/outbound")
async def read_outbound(user_id: uuid.UUID) -> list[dict]:
    """What this service sent out for one user in the last 30 days (account merges the lists)."""
    return await outbound.recent(user_id)


@router.post("/users/{user_id}/erase", summary="Erase a user's conversations and outbound log")
async def erase(
    user_id: uuid.UUID,
    body: EraseBody,  # home or not, everything of this user goes
    idempotency_key: IdempotencyKey,
    db: DbSession,
    response: Response,
) -> dict:
    state = await begin(db, idempotency_key, "copilot")
    if state == "run":
        try:
            await delete_all_conversations(db, user_id)  # commits
            sql = "DELETE FROM public.tb_outbound_log WHERE user_id = :u"
            await db.execute(text(sql), {"u": user_id})
            await finish(db, idempotency_key, "done")
        except Exception:
            await db.rollback()
            await finish(db, idempotency_key, "failed")
            raise
        return {"status": "done"}
    if state == "running":
        response.status_code = 202
    return {"status": state}
