from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.database import get_session

from .services import MetricService


def get_metric_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MetricService:
    return MetricService(session)
