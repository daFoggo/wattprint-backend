import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from wattprint_common.exceptions import codes
from wattprint_common.identity import GatewayIdentity, gateway_identity

from .utils import (
    DetailRestrictedError,
    HomeNotFoundError,
    HomeReadOnlyError,
    NotAuthenticatedError,
)


async def get_identity(request: Request) -> GatewayIdentity:
    """Who the gateway named. No fallback to the database or the JWT: the account tables belong to
    the account service (docs/system/architecture/target.md, section 6)."""
    if (who := gateway_identity(request)) is None:
        raise NotAuthenticatedError
    return who


Identity = Annotated[GatewayIdentity, Depends(get_identity)]


@dataclass(frozen=True)
class Member:
    """The caller's place in their home as the gateway named it; the rows are the account's."""

    home_id: uuid.UUID
    user_id: uuid.UUID | None
    role: str | None
    detail: str | None


async def get_membership(who: Identity) -> Member:
    if who.home_id is None:
        raise HomeNotFoundError
    return Member(home_id=who.home_id, user_id=who.account_id, role=who.role, detail=who.detail)


Membership = Annotated[Member, Depends(get_membership)]


async def get_writable_membership(member: Membership) -> Member:
    """A membership that may change the home's shared state: a demo viewer only reads."""
    if member.role == "viewer":
        raise HomeReadOnlyError
    return member


WritableMembership = Annotated[Member, Depends(get_writable_membership)]


async def get_detailed_membership(member: Membership) -> Member:
    """A membership that may see figures finer than a day (R4.3)."""
    if member.detail == "daily":
        raise DetailRestrictedError
    return member


DetailedMembership = Annotated[Member, Depends(get_detailed_membership)]

# What the membership dependencies answer, for the routes' `responses=`.
MEMBERSHIP_ERRORS = {401: "invalid_credentials", 404: "home_not_found"}
WRITABLE_ERRORS = codes(MEMBERSHIP_ERRORS, {403: "home_read_only"})
DETAILED_ERRORS = codes(MEMBERSHIP_ERRORS, {403: "detail_restricted"})
