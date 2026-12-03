from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from wattprint_common.exceptions import errors

from app.dependencies import DbSession
from app.modules.home.api import MEMBERSHIP_ERRORS, Home, Province

from .. import services
from ..dependencies import CurrentHome
from ..schemas import Weather
from ..utils import HomeLocationUnsetError

router = APIRouter()


@router.get(
    "/weather",
    summary="Weather now and the next 24 hours at the home's province",
    responses=errors(MEMBERSHIP_ERRORS, {404: "home_location_unset"}),
)
async def weather(
    home_id: CurrentHome, db: DbSession, lang: Annotated[Literal["vi", "en"], Query()] = "vi"
) -> Weather:
    home = await db.get(Home, home_id)
    province = await db.get(Province, home.province_code) if home.province_code else None
    if province is None:
        stored = await services.stored_weather(db, home_id, datetime.now(UTC), lang)
        if stored is None:
            raise HomeLocationUnsetError
        place, w = stored
        return Weather.model_validate(
            {"province": place, "source": "era5", "now": w.now, "next": w.next}
        )
    w = await services.weather_at(province.lat, province.lon, lang)
    return Weather.model_validate(
        {"province": province.name, "source": "openweather", "now": w.now, "next": w.next}
    )
