"""Who is asking, as the gateway named them (docs/architecture/target.md, section 6). Copilot reads
no account or home table: a request without the gateway's headers is refused."""

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from wattprint_common.identity import GatewayIdentity, gateway_identity

from copilot_service.settings import settings
from copilot_service.utils.exceptions import HomeNotFoundError, NotAuthenticatedError


async def get_identity(request: Request) -> GatewayIdentity:
    if (who := gateway_identity(request)) is None:
        raise NotAuthenticatedError
    return who


Identity = Annotated[GatewayIdentity, Depends(get_identity)]


@dataclass(frozen=True)
class Member:
    """The caller's place in their home as the gateway named it."""

    home_id: uuid.UUID
    user_id: uuid.UUID
    role: str | None
    # How fine the numbers sent to the model may be: 'daily' or 'hourly'. Never read from a table.
    detail: str


def ai_detail(header: str | None) -> str:
    """X-Home-Detail to Wappi's level. Absent or unknown = 'daily' (fail closed); the member's
    'full' follows the system default, as `home.ai_detail or default` did."""
    if header in ("daily", "hourly"):
        return header
    return settings.copilot_ai_detail_default if header == "full" else "daily"


async def get_membership(who: Identity) -> Member:
    if who.home_id is None:
        raise HomeNotFoundError
    return Member(who.home_id, who.account_id, who.role, ai_detail(who.detail))


Membership = Annotated[Member, Depends(get_membership)]
