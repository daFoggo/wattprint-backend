from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class HomeRead(BaseModel):
    """The home's profile as core's /internal/homes/{id} answers it, with the caller's role."""

    id: UUID
    name: str
    home_type: Literal["apartment", "house", "other"] | None
    floor_area_m2: Decimal | None
    occupants: int | None
    billing_cycle_day: int
    province_code: str | None
    role: Literal["owner", "member", "viewer"]
    detail: Literal["full", "daily"]  # how fine this account may see the home
    ai_detail: Literal["daily", "hourly"] | None  # None: the system default
    ai_detail_effective: Literal["daily", "hourly"]


class Invite(BaseModel):
    code: str  # shown once: only its hash is kept
    expires_at: datetime


class InviteAccept(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=32)


class MemberRead(BaseModel):
    user_id: UUID
    name: str | None
    email: str | None  # to the owner only
    role: Literal["owner", "member"]
    detail: Literal["full", "daily"]


class MemberUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    detail: Literal["full", "daily"]
