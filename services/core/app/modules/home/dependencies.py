from typing import Annotated

from fastapi import Depends, Request
from wattprint_common.identity import GatewayIdentity, gateway_identity

from .models import HomeMember
from .utils import (
    DetailRestrictedError,
    HomeNotFoundError,
    HomeReadOnlyError,
    NotAuthenticatedError,
)


async def get_identity(request: Request) -> GatewayIdentity:
    """Who the gateway named. No fallback to the database or the JWT: the account tables belong to
    the account service (docs/architecture/target.md, section 6)."""
    if (who := gateway_identity(request)) is None:
        raise NotAuthenticatedError
    return who


Identity = Annotated[GatewayIdentity, Depends(get_identity)]


async def get_membership(who: Identity) -> HomeMember:
    if who.home_id is None:
        raise HomeNotFoundError
    # Transient: never added to a session.
    return HomeMember(home_id=who.home_id, user_id=who.account_id, role=who.role, detail=who.detail)


Membership = Annotated[HomeMember, Depends(get_membership)]


async def get_writable_membership(member: Membership) -> HomeMember:
    """A membership that may change the home's shared state: a demo viewer only reads."""
    if member.role == "viewer":
        raise HomeReadOnlyError
    return member


WritableMembership = Annotated[HomeMember, Depends(get_writable_membership)]


async def get_detailed_membership(member: Membership) -> HomeMember:
    """A membership that may see figures finer than a day (R4.3)."""
    if member.detail == "daily":
        raise DetailRestrictedError
    return member


DetailedMembership = Annotated[HomeMember, Depends(get_detailed_membership)]
