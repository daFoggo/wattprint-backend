import base64
import hmac
import json
from typing import Any

from fastapi import APIRouter, Request, Response
from sqlalchemy import select

from app.common.exceptions import ForbiddenError
from app.common.identity import NONE
from app.config import settings
from app.dependencies import DbSession
from app.modules.home.api import HomeMember, is_demo_home

from ..services import consent, provision_user, realm_roles
from ..utils.exceptions import InactiveUserError, InvalidCredentialsError

router = APIRouter(prefix="/internal", tags=["internal"], include_in_schema=False)

ALL = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]


class ServiceKeyError(ForbiddenError):
    code = "service_key_invalid"
    message = "Internal route"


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


# ext_authz appends the original path and keeps the method, so every method and path lands here.
@router.api_route("/authz/{rest:path}", methods=ALL, summary="Gateway authorization")
async def authz(request: Request, db: DbSession) -> Response:
    key = request.headers.get("x-service-key", "")
    if not settings.internal_service_key or not hmac.compare_digest(
        key.encode(), settings.internal_service_key.encode()
    ):
        raise ServiceKeyError
    claims = _claims(request)
    try:
        user = await provision_user(db, claims)
    except KeyError, ValueError, AttributeError:
        raise InvalidCredentialsError from None
    if not user.is_active:
        raise InactiveUserError
    # shortcut: two queries on every request fill x-consents and x-home-demo, which no service reads
    # yet; drop them at M4 if still unread.
    # One row at most: uq_home_member_user_id allows a single home per user.
    member = await db.scalar(select(HomeMember).where(HomeMember.user_id == user.id))
    granted = [c.purpose for c in await consent.consents(db, user.id) if c.granted]
    headers = {
        "x-account-id": str(user.id),
        "x-home-id": str(member.home_id) if member else NONE,
        "x-home-role": member.role if member else NONE,
        "x-home-detail": member.detail if member else NONE,
        "x-home-demo": "true" if member and await is_demo_home(db, member.home_id) else "false",
        "x-home-owner": "true" if member and member.role == "owner" else "false",
        "x-consents": ",".join(granted) or NONE,
        "x-user-roles": ",".join(realm_roles(claims)) or NONE,
    }
    return Response(status_code=200, headers=headers)
