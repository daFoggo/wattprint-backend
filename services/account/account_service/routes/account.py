import asyncio
import hmac
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Request, Response
from wattprint_common.exceptions import errors

from account_service.database import DbSession
from account_service.settings import settings

from ..dependencies import (
    REAL_USER_ERRORS,
    RealUser,
    TokenClaims,
    client_ip,
    require_step_up,
)
from ..schemas import UserRead
from ..schemas.schema_account import (
    AccountRead,
    EmailChange,
    EmailChangeResult,
    EmailConfirm,
    NameUpdate,
    PasswordChangeResult,
    PasswordReset,
    PasswordUpdate,
    SessionRead,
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


@router.get(
    "/me/sessions",
    summary="List active Keycloak sessions for the caller",
    responses=errors(REAL_USER_ERRORS, {503: "account_admin_unavailable"}),
)
async def list_my_sessions(user: RealUser, claims: TokenClaims) -> list[SessionRead]:
    sid = claims.get("sid")
    return await account_settings.list_sessions(user, sid if isinstance(sid, str) else None)


@router.delete(
    "/me/sessions/{session_id}",
    status_code=204,
    summary="End one of the caller's active sessions",
    responses=errors(
        REAL_USER_ERRORS, {404: "session_not_found", 503: "account_admin_unavailable"}
    ),
)
async def delete_my_session(
    session_id: str, user: RealUser, db: DbSession, request: Request
) -> Response:
    await account_settings.revoke_session(db, user, session_id, client_ip(request))
    return Response(status_code=204)


@router.post(
    "/me/sessions/sign-out-others",
    status_code=204,
    summary="End every active session except the current one",
    responses=errors(REAL_USER_ERRORS, {503: "account_admin_unavailable"}),
)
async def sign_out_other_sessions(
    user: RealUser, claims: TokenClaims, db: DbSession, request: Request
) -> Response:
    sid = claims.get("sid")
    await account_settings.revoke_others(user, sid if isinstance(sid, str) else None)
    await account_settings.audit(db, user.id, "sessions_revoked", client_ip(request))
    await db.commit()
    return Response(status_code=204)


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


@router.put(
    "/me/password",
    summary="Set or change the account password (requires step-up)",
    responses=errors(
        REAL_USER_ERRORS,
        {
            403: "step_up_required",
            422: "password_policy",
            503: "account_admin_unavailable",
        },
    ),
)
async def update_my_password(
    body: PasswordUpdate,
    user: RealUser,
    claims: TokenClaims,
    db: DbSession,
    request: Request,
    background: BackgroundTasks,
    _: Annotated[None, Depends(require_step_up("password"))],
) -> PasswordChangeResult:
    sid = claims.get("sid")
    locale, sessions_revoked = await account_settings.change_password(
        db, user, body.new_password, sid if isinstance(sid, str) else None, client_ip(request)
    )
    background.add_task(
        account_settings.send_notice_mail,
        user.email,
        "password_changed",
        locale,
        sessions_revoked=sessions_revoked,
    )
    return PasswordChangeResult(sessions_revoked=sessions_revoked)


@router.post(
    "/me/email",
    status_code=202,
    summary="Send a 6-digit verification code to the requested new email (requires step-up)",
    responses=errors(
        REAL_USER_ERRORS,
        {
            403: "step_up_required",
            409: "email_taken",
            429: "rate_limited",
            503: "account_admin_unavailable, mail_unavailable",
        },
    ),
)
async def request_my_email_change(
    body: EmailChange,
    user: RealUser,
    db: DbSession,
    request: Request,
    _: Annotated[None, Depends(require_step_up("email"))],
) -> Response:
    await account_settings.request_email_change(db, user, body.new_email, client_ip(request))
    return Response(status_code=202)


@router.post(
    "/me/email/confirm",
    summary="Confirm the new email with the mailed 6-digit code",
    responses=errors(
        REAL_USER_ERRORS,
        {
            400: "code_invalid",
            409: "email_taken",
            503: "account_admin_unavailable",
        },
    ),
)
async def confirm_my_email_change(
    body: EmailConfirm,
    user: RealUser,
    claims: TokenClaims,
    db: DbSession,
    request: Request,
    background: BackgroundTasks,
) -> EmailChangeResult:
    sid = claims.get("sid")
    updated, old_email, locale, sessions_revoked = await account_settings.confirm_email_change(
        db, user, body.code, sid if isinstance(sid, str) else None, client_ip(request)
    )
    background.add_task(
        account_settings.send_notice_mail,
        old_email,
        "email_changed",
        locale,
        new_email=updated.email,
        sessions_revoked=sessions_revoked,
    )
    return EmailChangeResult(
        **UserRead.model_validate(updated).model_dump(),
        sessions_revoked=sessions_revoked,
    )


@router.delete(
    "/me/identities/google",
    status_code=204,
    summary="Unlink Google from the account (requires a password and step-up)",
    responses=errors(
        REAL_USER_ERRORS,
        {
            403: "step_up_required",
            409: "last_credential",
            503: "account_admin_unavailable",
        },
    ),
)
async def unlink_my_google(
    user: RealUser,
    db: DbSession,
    request: Request,
    _: Annotated[None, Depends(require_step_up("unlink_google"))],
) -> Response:
    await account_settings.unlink_google(db, user, client_ip(request))
    return Response(status_code=204)


@router.delete(
    "/me/totp",
    status_code=204,
    summary="Turn off two-factor authentication (requires step-up)",
    responses=errors(
        REAL_USER_ERRORS,
        {403: "step_up_required", 503: "account_admin_unavailable"},
    ),
)
async def disable_my_totp(
    user: RealUser,
    db: DbSession,
    request: Request,
    _: Annotated[None, Depends(require_step_up("totp_off"))],
) -> Response:
    await account_settings.disable_totp(db, user, client_ip(request))
    return Response(status_code=204)


@router.post(
    "/password-reset",
    status_code=202,
    summary="Request a password-reset email (public; always answers 202 unless rate-limited)",
    responses=errors({422: "validation_error", 429: "rate_limited"}),
)
async def request_password_reset(
    body: PasswordReset,
    request: Request,
    background: BackgroundTasks,
    x_demo_secret: Annotated[str, Header(alias="X-Demo-Secret")] = "",
    x_demo_visitor: Annotated[str, Header(alias="X-Demo-Visitor", max_length=64)] = "",
) -> Response:
    visitor = x_demo_visitor.strip()
    if (
        visitor
        and settings.wattprint_web_client_secret
        and hmac.compare_digest(
            x_demo_secret.encode(), settings.wattprint_web_client_secret.encode()
        )
    ):
        ip = visitor
    else:
        ip = client_ip(request)
    account_settings.check_reset_rate_limit(body.email, ip)
    background.add_task(account_settings.send_reset, body.email, ip)
    return Response(status_code=202)
