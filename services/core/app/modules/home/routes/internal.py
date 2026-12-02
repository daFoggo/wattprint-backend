import uuid

from fastapi import APIRouter
from wattprint_common.identity import require_service_key

from app.dependencies import DbSession

from ..dependencies import Member
from ..models import Home
from ..schemas import HomeRead
from ..services import erase_home, read_home
from ..utils import HomeNotFoundError

router = APIRouter(
    prefix="/internal/homes",
    tags=["internal"],
    include_in_schema=False,
    dependencies=[require_service_key],
)


@router.get("/{home_id}", summary="A home's profile, for the account service")
async def profile(home_id: uuid.UUID, db: DbSession) -> HomeRead:
    if await db.get(Home, home_id) is None:
        raise HomeNotFoundError
    # No membership here: the profile as a full-detail reader sees it; role and detail are the
    # caller's to ignore.
    member = Member(home_id=home_id, user_id=None, role="viewer", detail="full")
    return await read_home(db, member)


@router.post(
    "/{home_id}/erase",
    status_code=204,
    summary="Delete a home with its readings (temporary until the M3.2 erase)",
)
async def erase(home_id: uuid.UUID, db: DbSession) -> None:
    await erase_home(db, home_id)
