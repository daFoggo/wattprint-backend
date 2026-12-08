import uuid

from fastapi import APIRouter
from wattprint_common.exceptions import errors, upstream

from account_service.database import DbSession

from ..dependencies import MEMBERSHIP_ERRORS, USER_ERRORS, CurrentUser, Membership
from ..schemas import HomeRead, Invite, InviteAccept, MemberRead, MemberUpdate
from ..services import home as homes
from ..services import members

router = APIRouter(prefix="/homes", tags=["homes"])


@router.post(
    "/current/invites",
    status_code=201,
    summary="A one-time code to invite someone",
    responses=errors(MEMBERSHIP_ERRORS, {403: "home_owner_required, demo_home_read_only"}),
)
async def invite(member: Membership, db: DbSession) -> Invite:
    return await members.create_invite(db, member, await homes.is_demo_home(db, member.home_id))


@router.post(
    "/invites/accept",
    summary="Join a home with its code (seeing days only at first)",
    responses=errors(
        USER_ERRORS,
        {
            403: "guest_cannot_join",
            404: "invite_invalid",
            409: "already_has_home, home_closing",
            429: "invite_rate_limited",
        },
        upstream("energy"),
    ),
)
async def accept(body: InviteAccept, user: CurrentUser, db: DbSession) -> HomeRead:
    joined = await members.accept_invite(db, user, body.code)
    return await homes.read_home(joined.home_id, joined.role, joined.detail)


@router.get(
    "/current/members",
    summary="The household; addresses to the owner only",
    responses=errors(MEMBERSHIP_ERRORS, {403: "home_read_only"}),
)
async def list_members(member: Membership, db: DbSession) -> list[MemberRead]:
    return await members.list_members(db, member)


@router.patch(
    "/current/members/{user_id}",
    status_code=204,
    summary="How fine a member may see (owner)",
    responses=errors(MEMBERSHIP_ERRORS, {403: "home_owner_required", 404: "member_not_found"}),
)
async def set_member(
    user_id: uuid.UUID, body: MemberUpdate, member: Membership, db: DbSession
) -> None:
    await members.set_member_detail(db, member, user_id, body.detail)


@router.delete(
    "/current/members/{user_id}",
    status_code=204,
    summary="Remove a member (owner)",
    responses=errors(MEMBERSHIP_ERRORS, {403: "home_owner_required", 404: "member_not_found"}),
)
async def remove(user_id: uuid.UUID, member: Membership, db: DbSession) -> None:
    await members.remove_member(db, member, user_id)


@router.delete(
    "/current/membership",
    status_code=204,
    summary="Leave the home (a member)",
    responses=errors(MEMBERSHIP_ERRORS, {403: "home_read_only"}),
)
async def leave(member: Membership, db: DbSession) -> None:
    await members.leave(db, member)
