from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import select
from wattprint_common.identity import gateway_identity

from app.dependencies import DbSession
from app.modules.auth.api import CurrentUser

from .models import HomeMember
from .utils import DetailRestrictedError, HomeNotFoundError, HomeReadOnlyError


async def get_membership(request: Request, user: CurrentUser, db: DbSession) -> HomeMember:
    if who := gateway_identity(request):  # ext_authz already read the row: no query here
        if who.home_id is None:
            raise HomeNotFoundError
        # Transient: never added to a session.
        return HomeMember(
            home_id=who.home_id, user_id=who.account_id, role=who.role, detail=who.detail
        )
    # One row at most: uq_home_member_user_id allows a single home per user.
    member = await db.scalar(select(HomeMember).where(HomeMember.user_id == user.id))
    if member is None:
        raise HomeNotFoundError
    return member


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
