import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Any

from wattprint_common.exceptions import (
    AppError,
)

from text2sql_service.modules.database_connection.api import (
    DatabaseConnection,
)

from ..repositories.source_query_repository import SCOPE_TOKEN
from ..schemas import ChatIn
from ..utils.exceptions import Text2SqlClientDisconnectedError, Text2SqlConnectionNotFoundError
from .chat_events import clarification_event, done_event, sse
from .chat_service import ChatService
from .claim_scope import open_scope

logger = logging.getLogger("text2sql.chat")

KEEPALIVE_SECONDS = 10
INTERNAL_ERROR = "Lỗi không mong muốn khi xử lý câu hỏi."

ChatServiceFactory = Callable[[], AbstractAsyncContextManager[ChatService]]
Disconnected = Callable[[], Awaitable[bool]]

READY = object()
END = object()


def error_payload(error: Exception) -> dict[str, Any]:
    if isinstance(error, AppError):
        return {"code": error.code, "message": str(error)}
    return {"code": "internal_error", "message": INTERNAL_ERROR}


class ChatStream:
    def __init__(
        self, factory: ChatServiceFactory, body: ChatIn, disconnected: Disconnected | None = None
    ) -> None:
        self.factory = factory
        self.body = body
        self.disconnected = disconnected
        self.stopped = asyncio.Event()
        self.queue: asyncio.Queue[Any] = asyncio.Queue()
        self.task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        # Its own task and context. Never cancelled: a disconnect stops it at the next event.
        self.task = asyncio.create_task(self._work(), name="text2sql-chat")
        first = await self.queue.get()
        if isinstance(first, Exception):
            raise first

    async def events(self) -> AsyncIterator[str]:
        try:
            while True:
                try:
                    item = await asyncio.wait_for(self.queue.get(), KEEPALIVE_SECONDS)
                except TimeoutError:
                    if self.disconnected is not None and await self.disconnected():
                        return
                    yield ": keep-alive\n\n"
                    continue
                if item is END:
                    return
                yield item
        finally:
            self.stopped.set()

    async def _work(self) -> None:
        ready = False
        try:
            async with self.factory() as service:
                body = self.body
                if await service.session.get(DatabaseConnection, body.connection_id) is None:
                    raise Text2SqlConnectionNotFoundError()
                # The task has its own copy of the context, so the token does not leak.
                token, owner = await open_scope(service.session, body.claim)
                SCOPE_TOKEN.set(token)
                prepared = await service.prepare(
                    body.connection_id,
                    body.question,
                    body.chat_history,
                    owner or body.user_id,
                    body.resume_id,
                )
                ready = True
                self._put(READY)
                out = await service.execute(prepared, self._emit, self.stopped.is_set)
                if out.status == "needs_clarification":
                    self._put(sse("clarification", clarification_event(out)))
                self._put(sse("done", done_event(out)))
        except Exception as error:
            if not ready:
                self._put(error)
                return
            if isinstance(error, Text2SqlClientDisconnectedError):
                logger.info("Client ngắt kết nối giữa lượt chat")
            elif not isinstance(error, AppError):
                logger.exception("Lượt chat lỗi")
            self._put(sse("error", error_payload(error)))
        finally:
            if ready:
                self._put(END)

    def _emit(self, event: str, data: dict[str, Any]) -> None:
        if self.stopped.is_set():
            raise Text2SqlClientDisconnectedError()
        self._put(sse(event, data))

    def _put(self, item: Any) -> None:
        self.queue.put_nowait(item)
