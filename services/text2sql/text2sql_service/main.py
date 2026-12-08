import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from wattprint_common.exceptions import ErrorBody, errors, register_exception_handlers
from wattprint_common.request_id import RequestIdMiddleware, install_logging

from text2sql_service.database import DbSession
from text2sql_service.dependencies import check_service_key_configured, require_service_key
from text2sql_service.modules.business_model.api import router as business_model_router
from text2sql_service.modules.data_dictionary.api import router as data_dictionary_router
from text2sql_service.modules.database_connection.api import (
    connection_router as database_connection_router,
)
from text2sql_service.modules.database_connection.api import (
    metadata_router as database_metadata_router,
)
from text2sql_service.modules.expert_rule_management.api import router as expert_rule_router
from text2sql_service.modules.glossary_management.api import router as glossary_router
from text2sql_service.modules.metric_management.api import router as metric_router
from text2sql_service.modules.text2sql.api import register_triggers, warm_up_masker
from text2sql_service.modules.text2sql.api import router as text2sql_router

register_triggers()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    check_service_key_configured()
    warm_up = asyncio.create_task(asyncio.to_thread(warm_up_masker), name="pii-warm-up")
    yield
    await warm_up


SERVICE_AUTH = [Depends(require_service_key)]
# On every router: the service key (401), the error handlers below (422 has no list of problems
# here), and a database or an unset key that cannot serve (503).
COMMON = {
    **errors({401: "unauthorized", 503: "service_unavailable, database_unavailable"}),
    422: {"model": ErrorBody, "description": "validation_error"},
}
app = FastAPI(title="WattPrint text2sql service", lifespan=lifespan)
register_exception_handlers(app)
app.add_middleware(RequestIdMiddleware)
install_logging()
app.include_router(database_connection_router, dependencies=SERVICE_AUTH, responses=COMMON)
app.include_router(database_metadata_router, dependencies=SERVICE_AUTH, responses=COMMON)
app.include_router(data_dictionary_router, dependencies=SERVICE_AUTH, responses=COMMON)
app.include_router(business_model_router, dependencies=SERVICE_AUTH, responses=COMMON)
app.include_router(metric_router, dependencies=SERVICE_AUTH, responses=COMMON)
app.include_router(glossary_router, dependencies=SERVICE_AUTH, responses=COMMON)
app.include_router(expert_rule_router, dependencies=SERVICE_AUTH, responses=COMMON)
app.include_router(text2sql_router, dependencies=SERVICE_AUTH, responses=COMMON)


@app.get("/api/v1/health", tags=["system"])
async def health(db: DbSession) -> dict[str, str]:
    await db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.exception_handler(RequestValidationError)
def handle_validation_error(_request: Request, _error: RequestValidationError) -> JSONResponse:
    body = {"detail": "Dữ liệu yêu cầu không hợp lệ.", "code": "validation_error"}
    return JSONResponse(status_code=422, content=body)


@app.exception_handler(Exception)
def handle_unexpected_error(_request: Request, _error: Exception) -> JSONResponse:
    body = {"detail": "Đã xảy ra lỗi hệ thống.", "code": "internal_error"}
    return JSONResponse(status_code=500, content=body)
