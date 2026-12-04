"""Entry of the copilot service (docs/system/architecture/target.md, section 2)."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from wattprint_common import runtime
from wattprint_common.events import outbox_running
from wattprint_common.exceptions import register_exception_handlers
from wattprint_common.request_id import RequestIdMiddleware, install_logging

from copilot_service import consumers
from copilot_service.database import SessionLocal
from copilot_service.routes import router
from copilot_service.services import upkeep
from copilot_service.settings import settings


@asynccontextmanager
async def lifespan(_: FastAPI):
    runtime.configure(settings=settings, session_factory=SessionLocal)
    cleanup = asyncio.create_task(upkeep.loop())
    try:
        # The emitter of copilot.feedback.negative (its outbox rows go out from here) and the
        # consumer of the account events.
        async with outbox_running(SessionLocal, settings.rabbitmq_url), consumers.running():
            yield
    finally:
        cleanup.cancel()


app = FastAPI(title="WattPrint copilot service", lifespan=lifespan)

register_exception_handlers(app)
app.add_middleware(RequestIdMiddleware)
install_logging()

app.include_router(router, prefix="/api/v1")
