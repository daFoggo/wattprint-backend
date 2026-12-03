"""Sessions on another service's database, for the scripts that touch more than one."""

import os
import sys

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


def sessions(env: str) -> async_sessionmaker[AsyncSession]:
    """`env` names the service's database URL. No fallback: core's database still holds the old
    copies of those tables, and a script writing there would change nothing anyone reads."""
    url = os.environ.get(env) or sys.exit(f"set {env} (see README, Demo homes)")
    engine = create_async_engine(url)
    return async_sessionmaker(engine, expire_on_commit=False)
