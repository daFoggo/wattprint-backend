"""Entry of the notification service (docs/architecture/target.md, section 2)."""

from fastapi import FastAPI

from app.common.exceptions import register_exception_handlers
from app.common.request_id import RequestIdMiddleware, install_logging
from app.modules.notification.api import router

app = FastAPI(title="WattPrint notification service")

register_exception_handlers(app)
app.add_middleware(RequestIdMiddleware)
install_logging()

app.include_router(router, prefix="/api/v1")
