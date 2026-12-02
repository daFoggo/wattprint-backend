"""Entry of the notification service (docs/architecture/target.md, section 2)."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.common.exceptions import register_exception_handlers
from app.common.request_id import RequestIdMiddleware, install_logging
from app.modules.notification.api import router, start_workers, stop_workers


@asynccontextmanager
async def lifespan(_: FastAPI):
    tasks = start_workers()
    yield
    await stop_workers(tasks)


app = FastAPI(title="WattPrint notification service", lifespan=lifespan)

register_exception_handlers(app)
app.add_middleware(RequestIdMiddleware)
install_logging()

app.include_router(router, prefix="/api/v1")
