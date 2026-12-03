"""Sessions on another service's database, for the scripts that touch more than one."""

import os
import sys
from functools import cache

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


@cache  # one engine per database in a process
def _maker(url: str) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(create_async_engine(url), expire_on_commit=False)


def sessions(env: str) -> async_sessionmaker[AsyncSession]:
    """`env` names the service's database URL. No fallback: core's database still holds the old
    copies of those tables, and a script writing there would change nothing anyone reads."""
    url = os.environ.get(env) or sys.exit(f"set {env} (see README, Demo homes)")
    return _maker(url)
