"""Entry of the notification service (docs/system/architecture/target.md, section 2)."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from wattprint_common import runtime
from wattprint_common.exceptions import register_exception_handlers
from wattprint_common.request_id import RequestIdMiddleware, install_logging

from notification_service.api import router, start_workers, stop_workers
from notification_service.database import SessionLocal
from notification_service.settings import settings


@asynccontextmanager
async def lifespan(_: FastAPI):
    runtime.configure(settings=settings, session_factory=SessionLocal)
    tasks = start_workers()
    yield
    await stop_workers(tasks)


app = FastAPI(title="WattPrint notification service", lifespan=lifespan)

register_exception_handlers(app)
app.add_middleware(RequestIdMiddleware)
install_logging()

app.include_router(router, prefix="/api/v1")
