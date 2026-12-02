from fastapi import APIRouter, Response
from fastapi.responses import JSONResponse
from wattprint_common import outbound

from account_service.database import DbSession

from ..dependencies import AdminUser, AnyUser, Claims, CurrentUser
from ..schemas import Me, UserRead
from ..schemas.schema_consent import Consent, ConsentUpdate, OutboundRow, Purpose
from ..services import account, clients, consent
from ..services import user as users
from ..services.token import realm_roles

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", summary="Current user")
async def read_me(user: CurrentUser, claims: Claims) -> Me:
    return Me(**UserRead.model_validate(user).model_dump(), roles=realm_roles(claims))


@router.get("/me/consents", summary="Consent per purpose: wappi, voice, email (off until agreed)")
async def read_my_consents(user: CurrentUser, db: DbSession) -> list[Consent]:
    return await consent.consents(db, user.id)


@router.put("/me/consents/{purpose}", summary="Agree or withdraw: each change is a new record")
async def set_my_consent(
    purpose: Purpose, body: ConsentUpdate, user: CurrentUser, db: DbSession
) -> Consent:
    return await consent.set_consent(db, user.id, purpose, body.granted)


@router.get("/me/outbound", summary="What was sent outside WattPrint in the last 30 days")
async def read_my_outbound(user: CurrentUser, response: Response) -> list[OutboundRow]:
    """Our rows plus the notification service's, newest first. When that service cannot answer
    the list is ours alone and X-Missing-Services names it."""
    rows = [OutboundRow(**r) for r in await outbound.recent(user.id)]
    try:
        r = await clients.notification().request(
            "GET", "/internal/outbound", params={"user_id": str(user.id)}
        )
        rows += [OutboundRow(**x) for x in r.raise_for_status().json()]
    except clients.UNAVAILABLE:
        response.headers["X-Missing-Services"] = "notification"
    return sorted(rows, key=lambda x: x.created_at, reverse=True)


@router.delete(
    "/me",
    status_code=204,
    responses={202: {"description": "Not finished yet: it completes in the background"}},
    summary="Delete the account, and its home with all readings when its owner is the only member",
)
async def delete_me(user: AnyUser, db: DbSession) -> Response:
    state, saga_id = await account.delete_account(db, user)
    if state == "DONE":
        return Response(status_code=204)
    return JSONResponse({"saga_id": str(saga_id)}, status_code=202)


@router.get("", summary="List users (admin)")
async def list_users(_: AdminUser, db: DbSession, limit: int = 100) -> list[UserRead]:
    return [UserRead.model_validate(u) for u in await users.list_users(db, limit)]
