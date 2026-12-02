from fastapi import APIRouter

from .. import services
from ..database import DbSession
from ..dependencies import CallerId
from ..schemas import NotificationRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", summary="Messages sent to the caller, newest first (last 50)")
async def list_my_notifications(user_id: CallerId, db: DbSession) -> list[NotificationRead]:
    rows = await services.list_notifications(db, user_id)
    return [NotificationRead.model_validate(n) for n in rows]
