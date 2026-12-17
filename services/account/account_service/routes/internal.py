import asyncio
import base64
import json
import uuid
from typing import Any

from fastapi import APIRouter, Request, Response
from sqlalchemy import select, text
from wattprint_common.exceptions import NotFoundError
from wattprint_common.identity import NONE, require_service_key
from wattprint_common.outbound import consented_sql

from account_service.database import DbSession
from account_service.settings import settings

from ..models import DeletionSaga, HomeMember, User
from ..models.model_deletion_saga import TERMINAL
from ..services import clients, consent
from ..services import home as homes
from ..services.token import realm_roles
from ..services.user import provision_user
from ..utils.exceptions import AccountDeletingError, InactiveUserError, InvalidCredentialsError

router = APIRouter(
    prefix="/internal",
    tags=["internal"],
    include_in_schema=False,
    dependencies=[require_service_key],
)

ALL = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]


def _claims(request: Request) -> dict[str, Any]:
    """The payload Envoy's jwt_authn put in x-jwt-payload after it verified signature, issuer,
    audience and expiry of the Authorization token (the only place it reads one). What Envoy cannot
    check, typ and azp (.claude/rules/auth.md), is checked here."""
    raw = request.headers.get("x-jwt-payload", "")
    try:
        claims = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
    except ValueError:
        raise InvalidCredentialsError from None
    if (
        not isinstance(claims, dict)
        or claims.get("typ") != "Bearer"
        or claims.get("azp") not in settings.client_id_list
    ):
        raise InvalidCredentialsError
    return claims


async def _detail(member: HomeMember | None, path: str) -> str:
    """The member's level ('full'/'daily'). Toward copilot it is Wappi's effective level ('daily'
    or 'hourly'): the home's `ai_detail` or the system default, capped by the member's."""
    if member is None:
        return NONE
    if not path.startswith("api/v1/copilot"):
        return member.detail
    try:
        async with asyncio.timeout(1):  # inside ext_authz's 2s (envoy.yaml), or the caller gets 503
            # The first try times out inside the client, so its breaker counts it.
            home = await homes.read_home(member.home_id, member.role, member.detail, total_s=0.8)
        return home.ai_detail_effective
    except (*clients.UNAVAILABLE, TimeoutError):
        return "daily"


# ext_authz appends the original path and keeps the method, so every method and path lands here.
@router.api_route("/authz/{rest:path}", methods=ALL, summary="Gateway authorization")
async def authz(request: Request, db: DbSession) -> Response:
    claims = _claims(request)
    try:
        user = await provision_user(db, claims)
    except KeyError, ValueError, AttributeError:
        raise InvalidCredentialsError from None
    if not user.is_active:
        if await db.scalar(  # a deletion in progress is not a disabled account
            select(DeletionSaga.id)
            .where(DeletionSaga.user_id == user.id, DeletionSaga.state.notin_(TERMINAL))
            .limit(1)
        ):
            raise AccountDeletingError
        raise InactiveUserError
    # One row at most: uq_home_member_user_id allows a single home per user.
    member = await db.scalar(select(HomeMember).where(HomeMember.user_id == user.id))
    granted = [c.purpose for c in await consent.consents(db, user.id) if c.granted]
    demo = member is not None and await homes.is_demo_home(db, member.home_id)
    headers = {
        "x-account-id": str(user.id),
        "x-home-id": str(member.home_id) if member else NONE,
        "x-home-role": member.role if member else NONE,
        "x-home-detail": await _detail(member, request.path_params["rest"]),
        "x-home-demo": "true" if demo else "false",
        "x-home-owner": "true" if member and member.role == "owner" else "false",
        "x-consents": ",".join(granted) or NONE,
        "x-user-roles": ",".join(realm_roles(claims)) or NONE,
    }
    return Response(status_code=200, headers=headers)


@router.get("/homes/{home_id}/recipients", summary="Members of a home and who may be mailed")
async def recipients(home_id: uuid.UUID, db: DbSession) -> dict:
    rows = await db.execute(
        text(
            "SELECT u.id AS user_id, u.email, m.role, m.detail, u.is_active AS active, "
            f"{consented_sql('u.id', 'email')} AS email_consent "
            "FROM public.tb_home_member m JOIN public.tb_users u ON u.id = m.user_id "
            "WHERE m.home_id = :h ORDER BY u.id"
        ),
        {"h": home_id},
    )
    return {"members": [dict(r._mapping) for r in rows]}


@router.get("/users/{user_id}/recipient", summary="One user as a mail recipient")
async def recipient(user_id: uuid.UUID, db: DbSession) -> dict:
    user = await db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found", code="user_not_found")
    member = await db.scalar(select(HomeMember).where(HomeMember.user_id == user_id))
    consented = await db.scalar(text(f"SELECT {consented_sql(':u', 'email')}"), {"u": user_id})
    home = member and await homes.read_home(member.home_id, member.role, member.detail)
    return {
        "user_id": user.id,
        "email": user.email,
        "active": user.is_active,
        "role": member.role if member else None,
        "detail": member.detail if member else None,
        "email_consent": bool(consented),
        "home_id": member.home_id if member else None,
        "home_name": home.name if home else None,
    }


@router.get("/users/{user_id}/membership", summary="A user's role and detail level in a home")
async def membership(user_id: uuid.UUID, db: DbSession, home_id: uuid.UUID | None = None) -> dict:
    query = select(HomeMember).where(HomeMember.user_id == user_id)
    if home_id is not None:
        query = query.where(HomeMember.home_id == home_id)
    member = await db.scalar(query)
    if member is None:
        raise NotFoundError("Not a member", code="membership_not_found")
    # copilot's proposals made without a request (no gateway to name the consent)
    wappi = await db.scalar(text(f"SELECT {consented_sql(':u', 'wappi')}"), {"u": user_id})
    return {
        "role": member.role,
        "detail": member.detail,
        "home_id": member.home_id,
        "wappi_consent": bool(wappi),
    }
