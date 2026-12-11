from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from ..services.step_up import Purpose

Code6 = Annotated[str, StringConstraints(pattern=r"^\d{6}$")]


class StepUpRequest(BaseModel):
    purpose: Purpose


class StepUpVerify(BaseModel):
    purpose: Purpose
    code: Code6


class StepUpToken(BaseModel):
    token: str
    expires_in: Literal[300] = 300
