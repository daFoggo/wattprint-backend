import uuid
from typing import Annotated

from fastapi import APIRouter, Header, Response
from wattprint_common.exceptions import errors, upstream

from .. import services
from ..database import DbSession
from ..dependencies import CALLER_ERRORS, CallerId
from ..schemas import DeviceTokenDelete, DeviceTokenPut, NotificationRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get(
    "",
    summary="Messages sent to the caller, newest first (last 50)",
    responses=errors(CALLER_ERRORS),
)
async def list_my_notifications(user_id: CallerId, db: DbSession) -> list[NotificationRead]:
    rows = await services.list_notifications(db, user_id)
    return [
        NotificationRead.model_validate(n).model_copy(
            update={"conversation_id": uuid.UUID(n.ref) if n.nav_target == "wappi" else None}
        )
        for n in rows
    ]


@router.put(
    "/devices",
    status_code=204,
    summary="Register or transfer a push device token for the caller",
    responses=errors(CALLER_ERRORS),
)
async def put_device_token(body: DeviceTokenPut, user_id: CallerId, db: DbSession) -> Response:
    await services.register_device(db, user_id, body.token, body.platform)
    return Response(status_code=204)


@router.delete(
    "/devices",
    status_code=204,
    summary="Remove a push device token owned by the caller",
    responses=errors(CALLER_ERRORS),
)
async def delete_device_token(
    body: DeviceTokenDelete, user_id: CallerId, db: DbSession
) -> Response:
    await services.unregister_device(db, user_id, body.token)
    return Response(status_code=204)


@router.post(
    "/read-all",
    status_code=204,
    summary="Mark all of the caller's notifications read",
    responses=errors(CALLER_ERRORS),
)
async def read_all_notifications(user_id: CallerId, db: DbSession) -> Response:
    await services.mark_all_read(db, user_id)
    return Response(status_code=204)


@router.post(
    "/{notification_id}/read",
    status_code=204,
    summary="Mark one notification read",
    responses=errors(CALLER_ERRORS, {404: "notification_not_found"}),
)
async def read_one_notification(
    notification_id: uuid.UUID, user_id: CallerId, db: DbSession
) -> Response:
    await services.mark_read(db, user_id, notification_id)
    return Response(status_code=204)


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
