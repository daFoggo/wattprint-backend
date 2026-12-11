from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from ..services.step_up import Purpose

Code6 = Annotated[str, StringConstraints(pattern=r"^\d{6}$")]


class AccountRead(BaseModel):
    email: str
    email_verified: bool
    full_name: str | None
    has_password: bool
    totp_enabled: bool
    google_linked: bool


class NameUpdate(BaseModel):
    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
    ]


class StepUpRequest(BaseModel):
    purpose: Purpose


class StepUpVerify(BaseModel):
    purpose: Purpose
    code: Code6


class StepUpToken(BaseModel):
    token: str
    expires_in: Literal[300] = 300
