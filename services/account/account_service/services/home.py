"""What the account service knows of homes: its own member tables, and core's profile over HTTP."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.demo import demo_home_entries

from ..models import HomeMember, User
from ..schemas.schema_home import HomeRead
from . import clients


async def is_demo_home(db: AsyncSession, home_id: uuid.UUID) -> bool:
    """A demo home is one whose owner is a listed demo owner (wattprint_common.demo)."""
    owners = [h["owner"]["email"].lower() for h in demo_home_entries()]
    found = await db.scalar(
        select(HomeMember.home_id)
        .join(User, User.id == HomeMember.user_id)
        .where(HomeMember.home_id == home_id, User.email.in_(owners))
    )
    return found is not None


async def read_home(
    home_id: uuid.UUID, role: str, detail: str, total_s: float | None = None
) -> HomeRead:
    """The home's profile from core, as the account's `role` and `detail` see it."""
    r = await clients.energy().request("GET", f"/internal/homes/{home_id}", total_s=total_s)
    r.raise_for_status()
    profile = r.json() | {"role": role, "detail": detail}
    if detail == "daily":  # never finer than what this member may see
        profile["ai_detail_effective"] = "daily"
    return HomeRead.model_validate(profile)
