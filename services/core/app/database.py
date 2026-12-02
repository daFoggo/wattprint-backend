from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from wattprint_common import runtime
from wattprint_common.base_model import Base

from .config import settings

__all__ = ["Base", "SessionLocal", "engine", "get_session"]

engine = create_async_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
runtime.configure(settings=settings, session_factory=SessionLocal)  # every entrypoint imports this


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
