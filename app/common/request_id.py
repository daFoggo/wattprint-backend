"""X-Request-Id: Envoy makes one per request; every log line and service call carries it."""

import logging
import uuid
from contextvars import ContextVar

from starlette.types import ASGIApp, Message, Receive, Scope, Send

request_id: ContextVar[str] = ContextVar("request_id", default="-")
access = logging.getLogger("app.access")  # uvicorn's own access line runs outside the request


class RequestIdMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        sent = dict(scope["headers"]).get(b"x-request-id", b"").decode()[:64]
        rid = sent if sent.isprintable() and sent else str(uuid.uuid4())
        token = request_id.set(rid)
        status = 0

        async def with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message["headers"] = [*message["headers"], (b"x-request-id", rid.encode())]
            await send(message)

        try:
            await self.app(scope, receive, with_id)
        except Exception:  # the server's own traceback is logged outside this context
            access.exception("%s %s %s unhandled", rid, scope["method"], scope["path"])
            raise
        finally:
            access.info("%s %s %s %s", rid, scope["method"], scope["path"], status)
            request_id.reset(token)


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id.get()
        return True


def install_logging() -> None:
    """Put the id in front of every message that goes through a root handler."""
    fmt = logging.Formatter("%(levelname)s [%(request_id)s] %(name)s: %(message)s")
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(logging.StreamHandler())
    access.setLevel(logging.INFO)  # the root logger stays at WARNING
    for handler in root.handlers:
        handler.addFilter(RequestIdFilter())
        handler.setFormatter(fmt)
