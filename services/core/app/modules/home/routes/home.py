from datetime import date

from fastapi import APIRouter
from wattprint_common.exceptions import errors

from app.dependencies import DbSession
from app.modules.home.dependencies import MEMBERSHIP_ERRORS, WRITABLE_ERRORS

from .. import services
from ..dependencies import Identity, Membership, WritableMembership
from ..schemas import (
    HomeRead,
    HomeUpdate,
    PrivacyOverview,
    Province,
)

router = APIRouter()


@router.get(
    "/current",
    summary="The account's home: profile and the account's role in it",
    responses=errors(MEMBERSHIP_ERRORS),
)
async def read_current_home(member: Membership, db: DbSession) -> HomeRead:
    return await services.read_home(db, member)


@router.get(
    "/current/privacy",
    summary="What is kept of the home's use, for how long, since when",
    responses=errors(MEMBERSHIP_ERRORS),
)
async def read_privacy(member: Membership, who: Identity, db: DbSession) -> PrivacyOverview:
    return await services.privacy_overview(db, member, who.demo)


@router.patch(
    "/current",
    summary="Change the home's profile (owner only)",
    responses=errors(WRITABLE_ERRORS, {403: "home_owner_required", 422: "unknown_province"}),
)
async def update_current_home(
    patch: HomeUpdate, member: WritableMembership, db: DbSession
) -> HomeRead:
    return await services.update_home(db, member, patch)


@router.delete(
    "/current/history",
    status_code=204,
    summary="Erase the home's history before a day (all without one): owner only, not for demos",
    responses=errors(WRITABLE_ERRORS, {403: "home_owner_required, demo_home_read_only"}),
)
async def erase_my_history(
    member: WritableMembership, who: Identity, db: DbSession, before: date | None = None
) -> None:
    await services.erase_history(db, member, before, who.demo)


@router.get("/provinces", summary="Province-level units a home can be in")
async def list_provinces(db: DbSession) -> list[Province]:
    return [Province.model_validate(p) for p in await services.provinces(db)]
