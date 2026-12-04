from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.database import get_session

from .services import ExpertRuleService


def get_expert_rule_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ExpertRuleService:
    return ExpertRuleService(session)
