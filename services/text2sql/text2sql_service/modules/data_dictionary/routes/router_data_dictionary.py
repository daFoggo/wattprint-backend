import json
import logging
from collections.abc import AsyncIterator
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from wattprint_common.exceptions import (
    AppError,
    errors,
)

from ..dependencies import (
    get_data_dictionary_autofill_service,
    get_data_dictionary_service,
)
from ..schemas.schema_data_dictionary import (
    ColumnDictionariesIn,
    DictionaryStatsOut,
    DictionarySummaryOut,
    TableDictionaryIn,
    TableDictionaryOut,
)
from ..services import DataDictionaryAutofillService, DataDictionaryService
from ..services.autofill_service import AutofillPlan

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/api/v1",
    tags=["data-dictionary"],
    responses=errors({404: "dictionary_table_not_found, dictionary_connection_not_found"}),
)
DataDictionaryServiceDep = Annotated[DataDictionaryService, Depends(get_data_dictionary_service)]
AutofillServiceDep = Annotated[
    DataDictionaryAutofillService, Depends(get_data_dictionary_autofill_service)
]


@router.get("/tables/{table_id}/dictionary", response_model=TableDictionaryOut)
async def get_table_dictionary(
    table_id: UUID, service: DataDictionaryServiceDep
) -> TableDictionaryOut:
    return TableDictionaryOut.model_validate(await service.get_table_dictionary(table_id))


@router.put("/tables/{table_id}/dictionary", response_model=TableDictionaryOut)
async def save_table_dictionary(
    table_id: UUID,
    body: TableDictionaryIn,
    service: DataDictionaryServiceDep,
) -> TableDictionaryOut:
    response = TableDictionaryOut.model_validate(
        await service.save_table_dictionary(table_id, body.model_dump())
    )
    await service.session.commit()
    return response


@router.put("/tables/{table_id}/dictionary/columns", response_model=TableDictionaryOut)
async def save_column_dictionaries(
    table_id: UUID,
    body: ColumnDictionariesIn,
    service: DataDictionaryServiceDep,
) -> TableDictionaryOut:
    items = [item.model_dump() for item in body.columns]
    response = TableDictionaryOut.model_validate(
        await service.save_column_dictionaries(table_id, items)
    )
    await service.session.commit()
    return response


@router.post(
    "/tables/{table_id}/dictionary/autofill",
    responses=errors(
        {
            409: "dictionary_autofill_in_progress",
            503: "dictionary_autofill_unavailable",
        }
    ),
)
async def autofill_table_dictionary(
    table_id: UUID, service: AutofillServiceDep
) -> StreamingResponse:
    plan = await service.prepare(table_id)
    return StreamingResponse(
        _autofill_stream(service, plan),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _sse(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(jsonable_encoder(data), ensure_ascii=False)}\n\n"


async def _autofill_stream(
    service: DataDictionaryAutofillService, plan: AutofillPlan
) -> AsyncIterator[str]:
    try:
        async for event in service.events(plan):
            await service.session.commit()
            yield _sse(event.name, event.data)
    except AppError as error:
        await service.session.rollback()
        yield _sse("error", {"code": error.code, "message": str(error)})
    except Exception:
        await service.session.rollback()
        logger.exception("Data dictionary autofill failed (table_id=%s)", plan.table_id)
        yield _sse(
            "error",
            {
                "code": "dictionary_autofill_failed",
                "message": "Không thể tạo gợi ý từ điển dữ liệu.",
            },
        )
    finally:
        service.release(plan)


@router.get(
    "/database-connections/{connection_id}/dictionary-summary", response_model=DictionarySummaryOut
)
async def get_dictionary_summary(
    connection_id: UUID, service: DataDictionaryServiceDep
) -> DictionarySummaryOut:
    return DictionarySummaryOut.model_validate(await service.get_connection_summary(connection_id))


@router.get(
    "/database-connections/{connection_id}/dictionary-stats", response_model=DictionaryStatsOut
)
async def get_dictionary_stats(
    connection_id: UUID,
    service: DataDictionaryServiceDep,
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
) -> DictionaryStatsOut:
    return DictionaryStatsOut.model_validate(
        await service.get_connection_stats(connection_id, limit)
    )
