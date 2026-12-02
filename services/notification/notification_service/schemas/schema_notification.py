import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationRead(BaseModel):
    """What the owner sees of a message: never the payload or an address."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    channel: str
    status: str
    created_at: datetime
    sent_at: datetime | None
