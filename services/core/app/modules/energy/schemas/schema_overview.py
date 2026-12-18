from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Power(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ts: datetime
    watts: float


class Today(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kwh: float
    typical_kwh: float | None


class Overview(BaseModel):
    live: Power | None
    today: Today | None


class SeriesPoint(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ts: datetime
    avg_w: float
    min_w: float
    max_w: float
    energy_wh: float
    coarsened: bool = False


class AwayPeriod(BaseModel):
    """A stretch of a day or more when the home ran on standby only, found from its own history:
    whole local days (midnight to midnight) for a member who sees days only."""

    model_config = ConfigDict(from_attributes=True)

    start: datetime
    end: datetime
    kind: Literal["away"] = "away"
    confidence: float = Field(ge=0, le=1)
