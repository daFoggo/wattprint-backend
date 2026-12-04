"""Entry of the account service (docs/system/architecture/target.md, section 2)."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from wattprint_common import runtime
from wattprint_common.events import outbox_running
from wattprint_common.exceptions import register_exception_handlers
from wattprint_common.request_id import RequestIdMiddleware, install_logging

from account_service.database import SessionLocal
from account_service.routes import router
from account_service.services import account
from account_service.settings import settings


@asynccontextmanager
async def lifespan(_: FastAPI):
    runtime.configure(settings=settings, session_factory=SessionLocal)
    # The emitter of account.member.*: its outbox rows are published from here.
    sweep = asyncio.create_task(account.sweeper())  # resumes account deletions left half way
    try:
        async with outbox_running(SessionLocal, settings.rabbitmq_url):
            yield
    finally:
        sweep.cancel()


app = FastAPI(title="WattPrint account service", lifespan=lifespan)

register_exception_handlers(app)
app.add_middleware(RequestIdMiddleware)
install_logging()

app.include_router(router, prefix="/api/v1")
