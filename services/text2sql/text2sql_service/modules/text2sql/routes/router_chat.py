from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from wattprint_common.exceptions import errors

from text2sql_service.database import DbSession
from text2sql_service.modules.database_connection.api import (
    DatabaseConnection,
)

from ..dependencies import get_chat_service, get_chat_service_factory
from ..repositories.source_query_repository import SCOPE_TOKEN
from ..schemas import ChatIn, ChatOut
from ..services import ChatService
from ..services.chat_stream import ChatServiceFactory, ChatStream
from ..services.claim_scope import open_scope
from ..utils.exceptions import Text2SqlConnectionNotFoundError

router = APIRouter(
    responses=errors(
        {
            400: "text2sql_invalid_request",
            401: "unauthorized, text2sql_claim_rejected",
            404: "text2sql_connection_not_found, text2sql_clarification_not_found",
            503: "text2sql_index_unavailable, text2sql_agent_unavailable, text2sql_query_failed",
        }
    )
)

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}

ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
ChatServiceFactoryDep = Annotated[ChatServiceFactory, Depends(get_chat_service_factory)]


@router.post("/chat", response_model=ChatOut)
async def chat(body: ChatIn, session: DbSession, chat_service: ChatServiceDep) -> ChatOut:
    if await session.get(DatabaseConnection, body.connection_id) is None:
        raise Text2SqlConnectionNotFoundError()
    # Each request is its own task with its own copy of the context, so nothing leaks.
    token, owner = await open_scope(session, body.claim)
    SCOPE_TOKEN.set(token)
    return await chat_service.chat(
        body.connection_id, body.question, body.chat_history, owner or body.user_id, body.resume_id
    )


@router.post("/chat/stream", response_class=StreamingResponse)
async def chat_stream(
    body: ChatIn, request: Request, factory: ChatServiceFactoryDep
) -> StreamingResponse:
    stream = ChatStream(factory, body, request.is_disconnected)
    await stream.start()
    return StreamingResponse(stream.events(), media_type="text/event-stream", headers=SSE_HEADERS)
