import contextlib

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from wattprint_common.events import outbox_running
from wattprint_common.exceptions import register_exception_handlers
from wattprint_common.request_id import RequestIdMiddleware, install_logging

from . import consumers
from .config import settings
from .database import SessionLocal
from .modules.billing.routes import router as billing_router
from .modules.copilot.routes import internal_router as copilot_internal_router
from .modules.copilot.routes import router as copilot_router
from .modules.energy.routes import internal_router as energy_internal_router
from .modules.energy.routes import router as energy_router
from .modules.expect.routes import router as expect_router
from .modules.home.routes import internal_router as home_internal_router
from .modules.home.routes import router as home_router
from .modules.insight.routes import internal_router as insight_internal_router
from .modules.insight.routes import router as insight_router
from .modules.ops.routes import router as ops_router
from .modules.tools.routes import internal_router as tools_internal_router
from .routers import health


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI):
    async with outbox_running(SessionLocal, settings.rabbitmq_url), consumers.running():
        yield


app = FastAPI(
    lifespan=lifespan,
    title=settings.project_name,
    version=settings.version,
    openapi_tags=[
        {"name": "system", "description": "Health and diagnostics"},
    ],
)

register_exception_handlers(app)
app.add_middleware(RequestIdMiddleware)
install_logging()

if settings.cors_origin_list:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

for router in (
    health.router,
    home_router,
    home_internal_router,
    energy_router,
    energy_internal_router,
    expect_router,
    billing_router,
    insight_router,
    insight_internal_router,
    copilot_router,
    copilot_internal_router,
    tools_internal_router,
    ops_router,
):
    app.include_router(router, prefix="/api/v1")
