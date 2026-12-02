"""The notification service's own database: own Base, engine and session, never app.database."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from wattprint_common.base_model import NAMING

from notification_service.settings import settings


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)


engine = create_async_engine(settings.notification_database_url, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


DbSession = Annotated[AsyncSession, Depends(get_session)]
