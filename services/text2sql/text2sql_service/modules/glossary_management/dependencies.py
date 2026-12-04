from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.database import get_session

from .services import GlossaryService


def get_glossary_service(session: Annotated[AsyncSession, Depends(get_session)]) -> GlossaryService:
    return GlossaryService(session)
