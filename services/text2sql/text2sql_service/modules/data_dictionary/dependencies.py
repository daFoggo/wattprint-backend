from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.database import get_session

from .services import DataDictionaryAutofillService, DataDictionaryService


def get_data_dictionary_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> DataDictionaryService:
    return DataDictionaryService(session)


def get_data_dictionary_autofill_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> DataDictionaryAutofillService:
    return DataDictionaryAutofillService(session)
