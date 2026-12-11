from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from ..services.step_up import Purpose
from .schema_user import UserRead

Code6 = Annotated[str, StringConstraints(pattern=r"^\d{6}$")]
EmailAddress = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=320,
        pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",
    ),
]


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


class SessionRead(BaseModel):
    id: str
    ip: str
    started: datetime
    last_access: datetime
    clients: list[str]
    current: bool


class PasswordUpdate(BaseModel):
    new_password: Annotated[str, StringConstraints(min_length=1, max_length=256)]


class PasswordChangeResult(BaseModel):
    sessions_revoked: bool


class EmailChange(BaseModel):
    new_email: EmailAddress


class EmailConfirm(BaseModel):
    code: Code6


class EmailChangeResult(UserRead):
    sessions_revoked: bool


class PasswordReset(BaseModel):
    email: EmailAddress
