from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.database import get_session

from .services import ConnectionService, MetadataService


def get_connection_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ConnectionService:
    return ConnectionService(session)


def get_metadata_service(session: Annotated[AsyncSession, Depends(get_session)]) -> MetadataService:
    return MetadataService(session)
