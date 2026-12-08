from typing import Annotated
from urllib.parse import parse_qs

from fastapi import APIRouter, Depends, Header, Request
from wattprint_common.exceptions import errors, upstream
from wattprint_common.identity import from_gateway

from account_service.database import DbSession

from ..dependencies import USER_ERRORS, CurrentUser
from ..schemas import DemoHome, DemoTokens, HomeRead
from ..services import demo

router = APIRouter(prefix="/demo", tags=["demo"])
GUEST_503 = {503: "demo_unavailable (Keycloak), demo_full"}


# Public on purpose: the sign-in page shows them before anyone has an account.
@router.get("/homes", summary="Demo homes a signed-in account can view (no token)")
async def list_demo_homes(db: DbSession) -> list[DemoHome]:
    return await demo.demo_homes(db)


@router.post(
    "/homes/{key}/view",
    summary="View a demo home read-only from this account (not for members of a real home)",
    responses=errors(
        USER_ERRORS,
        {404: "demo_home_not_found", 409: "demo_not_for_members"},
        upstream("energy"),
    ),
)
async def view_demo_home(key: str, user: CurrentUser, db: DbSession) -> HomeRead:
    return await demo.view_demo_home(db, user, key)


# No token: the visitor has no account yet. Only the dashboard may ask (it sends its client secret)
# and it names the visitor's address for the per-visitor cap.
@router.post(
    "/homes/{key}/guest",
    summary="A new guest account viewing that demo home, signed in for the dashboard (its tokens)",
    responses=errors(
        {403: "demo_forbidden", 404: "demo_home_not_found", 429: "demo_rate_limited"}, GUEST_503
    ),
)
async def create_guest(
    key: str,
    db: DbSession,
    x_demo_secret: Annotated[str, Header()] = "",
    x_demo_visitor: Annotated[str, Header(max_length=64)] = "",
) -> DemoTokens:
    return await demo.create_guest(db, key, secret=x_demo_secret, visitor=x_demo_visitor)


# The mobile app's three. Public, with no secret: an app cannot keep one.
@router.post(
    "/homes/{key}/guest/mobile",
    summary="A new guest account viewing that demo home, for the mobile app (its tokens)",
    responses=errors({404: "demo_home_not_found", 429: "demo_rate_limited"}, GUEST_503),
)
async def create_mobile_guest(key: str, request: Request, db: DbSession) -> DemoTokens:
    # The address the gateway saw (it overwrites the header), never one the caller names.
    if from_gateway(request):
        visitor = request.headers.get("x-client-ip", "")
    else:
        visitor = request.client.host if request.client else ""
    return await demo.create_guest(db, key, visitor=visitor, channel="mobile")


async def _form_refresh_token(request: Request) -> str:
    # The form the app already sends Keycloak (stdlib: no multipart dependency for one field).
    fields = parse_qs((await request.body()).decode(errors="replace"))
    return fields.get("refresh_token", [""])[0]


RefreshToken = Annotated[str, Depends(_form_refresh_token)]
_FORM = {
    "requestBody": {
        "required": True,
        "content": {
            "application/x-www-form-urlencoded": {
                "schema": {
                    "type": "object",
                    "properties": {"refresh_token": {"type": "string"}},
                    "required": ["refresh_token"],
                }
            }
        },
    }
}


@router.post(
    "/guest/refresh",
    summary="New tokens for a demo guest's session (no token; guests only)",
    responses=errors({400: "invalid_grant", 503: "demo_unavailable"}),
    openapi_extra=_FORM,
)
async def refresh_guest(token: RefreshToken, db: DbSession) -> DemoTokens:
    return await demo.refresh_guest(db, token)


@router.post(
    "/guest/logout",
    summary="Ends a demo guest's session (no token; guests only)",
    status_code=204,
    responses=errors({400: "invalid_grant", 503: "demo_unavailable"}),
    openapi_extra=_FORM,
)
async def logout_guest(token: RefreshToken, db: DbSession) -> None:
    await demo.logout_guest(db, token)
