import time
from typing import Annotated, Any

import jwt
from fastapi import Depends, Header, Request
from fastapi.security import OAuth2AuthorizationCodeBearer
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool
from wattprint_common.demo import GUEST_DOMAIN
from wattprint_common.exceptions import codes
from wattprint_common.identity import gateway_identity

from account_service.database import DbSession
from account_service.settings import settings

from .models import HomeMember, User
from .services import step_up
from .services.token import decode_access_token, realm_roles
from .services.user import provision_user
from .utils.exceptions import (
    AdminRequiredError,
    GuestAccountError,
    HomeNotFoundError,
    IdentityProviderUnavailableError,
    InactiveUserError,
    InvalidCredentialsError,
    StepUpRequiredError,
)

_oidc = f"{settings.keycloak_issuer}/protocol/openid-connect"


class _GatewayAwareScheme(OAuth2AuthorizationCodeBearer):
    async def __call__(self, request: Request) -> str | None:
        # Behind the gateway the JWT was checked there; no bearer token is needed here.
        return "" if gateway_identity(request) else await super().__call__(request)


oauth2_scheme = _GatewayAwareScheme(
    authorizationUrl=f"{_oidc}/auth",
    tokenUrl=f"{_oidc}/token",
    scheme_name="OAuth2AuthorizationCodeBearer",  # the name clients and tests know
)


async def get_claims(
    request: Request, token: Annotated[str, Depends(oauth2_scheme)]
) -> dict[str, Any]:
    if who := gateway_identity(request):
        return {"gateway_account": who.account_id, "realm_access": {"roles": list(who.roles)}}
    try:
        # PyJWKClient does blocking I/O when it fetches the keys.
        return await run_in_threadpool(decode_access_token, token)
    except jwt.PyJWKClientConnectionError:
        raise IdentityProviderUnavailableError from None
    except jwt.PyJWKClientError, jwt.InvalidTokenError:  # unknown kid, bad signature, expired...
        raise InvalidCredentialsError from None


Claims = Annotated[dict[str, Any], Depends(get_claims)]


async def get_any_user(claims: Claims, db: DbSession) -> User:
    """The caller's account, active or not (an account being deleted answers its own DELETE)."""
    if "gateway_account" in claims:
        user = await db.get(User, claims["gateway_account"])
        if user is None:
            raise InvalidCredentialsError
        return user
    try:
        return await provision_user(db, claims)
    except KeyError, ValueError, AttributeError:  # no usable `email` or Keycloak `sub`
        raise InvalidCredentialsError from None


async def get_current_user(user: Annotated[User, Depends(get_any_user)]) -> User:
    if not user.is_active:
        raise InactiveUserError
    return user


AnyUser = Annotated[User, Depends(get_any_user)]
CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_real_any_user(user: AnyUser) -> User:
    if user.email.lower().endswith(f"@{GUEST_DOMAIN}"):
        raise GuestAccountError
    return user


RealAnyUser = Annotated[User, Depends(get_real_any_user)]


async def get_real_user(user: CurrentUser) -> User:
    if user.email.lower().endswith(f"@{GUEST_DOMAIN}"):
        raise GuestAccountError
    return user


RealUser = Annotated[User, Depends(get_real_user)]


async def get_token_claims(request: Request, user: AnyUser) -> dict[str, Any]:
    """Verify the forwarded bearer token (Envoy keeps Authorization) and bind it to `user`."""
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        raise InvalidCredentialsError
    try:
        claims = await run_in_threadpool(decode_access_token, auth[7:])
    except jwt.PyJWKClientConnectionError:
        raise IdentityProviderUnavailableError from None
    except jwt.PyJWKClientError, jwt.InvalidTokenError:
        raise InvalidCredentialsError from None
    if not user.keycloak_sub or claims.get("sub") != user.keycloak_sub:
        raise InvalidCredentialsError
    return claims


TokenClaims = Annotated[dict[str, Any], Depends(get_token_claims)]


def client_ip(request: Request) -> str:
    header = request.headers.get("x-client-ip", "").strip()
    if header:
        return header
    return request.client.host if request.client else ""


def require_step_up(purpose: step_up.Purpose):
    """Require a fresh browser sign-in (`auth_time` <= 300 s) or a valid `X-Step-Up` token."""

    async def _check(
        user: AnyUser,
        claims: TokenClaims,
        db: DbSession,
        x_step_up: Annotated[str | None, Header(alias="X-Step-Up")] = None,
    ) -> None:
        auth_time = claims.get("auth_time")
        if (
            isinstance(auth_time, int | float)
            and not isinstance(auth_time, bool)
            and time.time() - auth_time <= step_up.AUTH_TIME_MAX_AGE_S
        ):
            return
        if x_step_up and await step_up.consume_token(db, user.id, purpose, x_step_up):
            return
        raise StepUpRequiredError

    return _check


async def require_admin(user: CurrentUser, claims: Claims) -> User:
    if "admin" not in realm_roles(claims):
        raise AdminRequiredError
    return user


AdminUser = Annotated[User, Depends(require_admin)]


async def get_membership(user: CurrentUser, db: DbSession) -> HomeMember:
    """The caller's membership, from the account's own table (one home per user)."""
    member = await db.scalar(select(HomeMember).where(HomeMember.user_id == user.id))
    if member is None:
        raise HomeNotFoundError
    return member


Membership = Annotated[HomeMember, Depends(get_membership)]

# What these dependencies answer, for the routes' `responses=`.
USER_ERRORS = {
    401: "invalid_credentials",
    403: "inactive_user",
    503: "identity_provider_unavailable",  # the JWKS fetch, when the token is not the gateway's
}
MEMBERSHIP_ERRORS = codes(USER_ERRORS, {404: "home_not_found"})
REAL_USER_ERRORS = codes(USER_ERRORS, {403: "guest_account"})
