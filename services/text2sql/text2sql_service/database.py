from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import URL, make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from text2sql_service.settings import settings


def async_url(url: str | URL) -> URL:
    """Stored and configured URLs say psycopg; connections run on asyncpg."""
    parsed = make_url(url)
    if parsed.drivername != "postgresql+psycopg":
        return parsed
    query = dict(parsed.query)
    # asyncpg spells libpq's sslmode `ssl`.
    if "sslmode" in query:
        query["ssl"] = query.pop("sslmode")
    return parsed.set(drivername="postgresql+asyncpg", query=query)


@lru_cache(maxsize=1)
def get_async_engine() -> AsyncEngine:
    return create_async_engine(async_url(settings.require_database_url()), pool_pre_ping=True)


@lru_cache(maxsize=1)
def get_async_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_async_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    # Closing the session rolls back whatever was not committed.
    async with get_async_session_factory()() as session:
        yield session


DbSession = Annotated[AsyncSession, Depends(get_session)]
