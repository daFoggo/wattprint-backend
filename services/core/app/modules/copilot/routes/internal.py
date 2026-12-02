import logging
import uuid

from fastapi import APIRouter, Response
from sqlalchemy import text
from wattprint_common.identity import require_service_key

from app.common.erase import EraseBody, IdempotencyKey, begin, finish
from app.dependencies import DbSession

from ..services import delete_all_conversations

log = logging.getLogger("core.erase")

# Temporary prefix: COPILOT_URL points here until the copilot service (M4) has its own app.
router = APIRouter(
    prefix="/internal/copilot",
    tags=["internal"],
    include_in_schema=False,
    dependencies=[require_service_key],
)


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
