from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

HomeType = Literal["apartment", "house", "other"]


class Province(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    name: str


class HomeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    home_type: HomeType | None
    floor_area_m2: Decimal | None
    occupants: int | None
    billing_cycle_day: int
    province_code: str | None
    role: Literal["owner", "member", "viewer"]
    detail: Literal["full", "daily"]  # how fine this account may see the home
    ai_detail: Literal["daily", "hourly"] | None  # None: the system default
    ai_detail_effective: Literal["daily", "hourly"]


class KeptLevel(BaseModel):
    level: Literal["raw", "1m", "1h", "1d"]
    keep_days: int | None  # None: nothing drops it
    oldest: date | None  # None: nothing stored


class PrivacyOverview(BaseModel):
    levels: list[KeptLevel]
    erased_before: date | None
    can_erase: bool  # the owner of a home that is not a demo


class HomeUpdate(BaseModel):
    """Fields left out are kept; null clears an optional one."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    home_type: HomeType | None = None
    floor_area_m2: Decimal | None = Field(default=None, ge=1, le=10_000, decimal_places=2)
    occupants: int | None = Field(default=None, ge=1, le=30)
    billing_cycle_day: int | None = Field(default=None, ge=1, le=28)
    province_code: str | None = Field(default=None, max_length=16)
    ai_detail: Literal["daily", "hourly"] | None = None  # null: back to the system default
