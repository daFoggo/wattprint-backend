from typing import Annotated

from fastapi import APIRouter, Header
from wattprint_common.exceptions import errors, upstream

from .. import services
from ..database import DbSession
from ..dependencies import CALLER_ERRORS, CallerId
from ..schemas import NotificationRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get(
    "",
    summary="Messages sent to the caller, newest first (last 50)",
    responses=errors(CALLER_ERRORS),
)
async def list_my_notifications(user_id: CallerId, db: DbSession) -> list[NotificationRead]:
    rows = await services.list_notifications(db, user_id)
    return [NotificationRead.model_validate(n) for n in rows]


@router.post(
    "/test",
    status_code=202,
    summary="Queue a test mail to the caller",
    responses=errors(CALLER_ERRORS, {409: "no_email_consent"}, upstream("account")),
)
async def send_test_mail(
    user_id: CallerId,
    db: DbSession,
    idempotency_key: Annotated[str, Header(min_length=1, max_length=200)],
) -> dict[str, str]:
    return await services.send_test(db, user_id, idempotency_key)
