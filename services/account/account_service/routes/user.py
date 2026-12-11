import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from fastapi.responses import JSONResponse
from wattprint_common.exceptions import errors

from account_service.database import DbSession

from ..dependencies import (
    USER_ERRORS,
    AdminUser,
    Claims,
    CurrentUser,
    RealAnyUser,
    require_step_up,
)
from ..schemas import Me, UserRead
from ..schemas.schema_consent import Consent, ConsentUpdate, OutboundRow, Purpose
from ..services import account, clients, consent
from ..services import user as users
from ..services.token import realm_roles

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    summary="Current user",
    responses=errors(USER_ERRORS),
)
async def read_me(user: CurrentUser, claims: Claims) -> Me:
    return Me(**UserRead.model_validate(user).model_dump(), roles=realm_roles(claims))


@router.get(
    "/me/consents",
    summary="Consent per purpose: wappi, voice, email (off until agreed)",
    responses=errors(USER_ERRORS),
)
async def read_my_consents(user: CurrentUser, db: DbSession) -> list[Consent]:
    return await consent.consents(db, user.id)


@router.put(
    "/me/consents/{purpose}",
    summary="Agree or withdraw: each change is a new record",
    responses=errors(USER_ERRORS),
)
async def set_my_consent(
    purpose: Purpose, body: ConsentUpdate, user: CurrentUser, db: DbSession
) -> Consent:
    return await consent.set_consent(db, user.id, purpose, body.granted)


@router.get(
    "/me/outbound",
    summary="What was sent outside WattPrint in the last 30 days",
    responses=errors(USER_ERRORS),
)
async def read_my_outbound(user: CurrentUser, response: Response) -> list[OutboundRow]:
    """The rows of every service that sends, newest first. X-Missing-Services names the ones
    that could not answer."""
    senders = {
        "energy": (clients.energy, "/internal/energy/outbound"),
        "copilot": (clients.copilot, "/internal/outbound"),
        "notification": (clients.notification, "/internal/outbound"),
    }

    async def ask(client, path) -> list[OutboundRow]:
        r = await client().request("GET", path, params={"user_id": str(user.id)})
        return [OutboundRow(**x) for x in r.raise_for_status().json()]

    answers = await asyncio.gather(*(ask(*s) for s in senders.values()), return_exceptions=True)
    rows, missing = {}, []
    for name, got in zip(senders, answers, strict=True):
        if isinstance(got, clients.UNAVAILABLE):
            missing.append(name)
        elif isinstance(got, BaseException):
            raise got
        else:  # until the databases split, energy and copilot read one table: keep a row once
            rows |= {x.model_dump_json(): x for x in got}
    if missing:
        response.headers["X-Missing-Services"] = ",".join(missing)
    return sorted(rows.values(), key=lambda x: x.created_at, reverse=True)


@router.delete(
    "/me",
    status_code=204,
    responses={
        **errors(
            USER_ERRORS,
            {
                403: "guest_account, step_up_required",
                409: "home_has_members, account_deleting",
                503: "account_delete_unavailable",
            },
        ),
        202: {"description": "Not finished yet: it completes in the background"},
    },
    summary="Delete the account, and its home with all readings when its owner is the only member",
)
async def delete_me(
    user: RealAnyUser,
    db: DbSession,
    _: Annotated[None, Depends(require_step_up("delete"))],
) -> Response:
    state, saga_id = await account.delete_account(db, user)
    if state == "DONE":
        return Response(status_code=204)
    return JSONResponse({"saga_id": str(saga_id)}, status_code=202)


@router.get(
    "",
    summary="List users (admin)",
    responses=errors(USER_ERRORS, {403: "admin_required"}),
)
async def list_users(_: AdminUser, db: DbSession, limit: int = 100) -> list[UserRead]:
    return [UserRead.model_validate(u) for u in await users.list_users(db, limit)]
