import asyncio

from fastapi import APIRouter, Request, Response
from wattprint_common.exceptions import errors

from account_service.database import DbSession

from ..dependencies import REAL_USER_ERRORS, RealUser, client_ip
from ..schemas import UserRead
from ..schemas.schema_account import (
    AccountRead,
    NameUpdate,
    StepUpRequest,
    StepUpToken,
    StepUpVerify,
)
from ..services import account_settings, keycloak_admin, mail, step_up
from ..utils.exceptions import StepUpBrowserError

router = APIRouter(prefix="/users", tags=["account"])


@router.get(
    "/me/account",
    summary="Read account security and sign-in methods",
    responses=errors(REAL_USER_ERRORS, {503: "account_admin_unavailable"}),
)
async def read_my_account(user: RealUser) -> AccountRead:
    return await account_settings.read_account(user)


@router.patch(
    "/me",
    summary="Update the caller's display name",
    responses=errors(REAL_USER_ERRORS, {422: "validation_error", 503: "account_admin_unavailable"}),
)
async def update_my_name(
    body: NameUpdate, user: RealUser, db: DbSession, request: Request
) -> UserRead:
    updated = await account_settings.rename(db, user, body.full_name, client_ip(request))
    return UserRead.model_validate(updated)


@router.post(
    "/me/step-up",
    status_code=202,
    summary="Send a 6-digit verification code to the account email",
    responses=errors(
        REAL_USER_ERRORS,
        {
            409: "step_up_browser",
            429: "rate_limited",
            503: "account_admin_unavailable, mail_unavailable",
        },
    ),
)
async def request_step_up(
    body: StepUpRequest, user: RealUser, db: DbSession, request: Request
) -> Response:
    assert user.keycloak_sub is not None
    rep, creds = await asyncio.gather(
        keycloak_admin.get_user(user.keycloak_sub),
        keycloak_admin.credentials(user.keycloak_sub),
    )
    if any(c.get("type") == "otp" for c in creds):
        raise StepUpBrowserError
    code = await step_up.issue_code(db, user, body.purpose)
    try:
        await mail.send(user.email, "code", keycloak_admin.user_locale(rep), code=code)
    except Exception:
        await db.rollback()
        raise
    await account_settings.audit(db, user.id, "step_up_sent", client_ip(request))
    await db.commit()
    return Response(status_code=202)


@router.post(
    "/me/step-up/verify",
    summary="Exchange a mailed 6-digit code for a single-use step-up token",
    responses=errors(REAL_USER_ERRORS, {400: "code_invalid"}),
)
async def verify_step_up(
    body: StepUpVerify, user: RealUser, db: DbSession, request: Request
) -> StepUpToken:
    await step_up.check_code(db, user.id, body.purpose, body.code)
    token = await step_up.issue_token(db, user.id, body.purpose)
    await account_settings.audit(db, user.id, "step_up_verified", client_ip(request))
    await db.commit()
    return StepUpToken(token=token, expires_in=300)
