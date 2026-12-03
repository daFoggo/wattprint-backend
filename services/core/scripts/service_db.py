"""Sessions on another service's database, for the scripts that touch more than one."""

import os

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings


def sessions(env: str) -> async_sessionmaker[AsyncSession]:
    """`env` names the service's database URL; unset = the shared one (before the M5 cutover)."""
    engine = create_async_engine(os.environ.get(env) or settings.database_url)
    return async_sessionmaker(engine, expire_on_commit=False)
