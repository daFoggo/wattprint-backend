import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

DeviceTokenStr = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4096)
]


class NotificationRead(BaseModel):
    """What the owner sees of a message: never the payload or an address."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    channel: str
    status: str
    title: str
    body: str
    target: str | None = Field(validation_alias="nav_target")
    # Set only for target 'wappi': the conversation Wappi prepared (the row's ref).
    conversation_id: uuid.UUID | None = None
    created_at: datetime
    sent_at: datetime | None
    read_at: datetime | None


class DeviceTokenPut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: DeviceTokenStr
    platform: Literal["android"]


class DeviceTokenDelete(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: DeviceTokenStr
