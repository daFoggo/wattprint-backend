from fastapi import APIRouter
from wattprint_common.exceptions import errors

from .. import services
from ..database import DbSession
from ..dependencies import CALLER_ERRORS, CallerId
from ..schemas import Preferences, PreferencesUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me/preferences",
    summary="The account's display and notification choices",
    responses=errors(CALLER_ERRORS),
)
async def read_my_preferences(user_id: CallerId, db: DbSession) -> Preferences:
    return await services.read_preferences(db, user_id)


@router.patch(
    "/me/preferences",
    summary="Change the account's display and notification choices",
    responses=errors(CALLER_ERRORS),
)
async def update_my_preferences(
    patch: PreferencesUpdate, user_id: CallerId, db: DbSession
) -> Preferences:
    return await services.update_preferences(db, user_id, patch)
