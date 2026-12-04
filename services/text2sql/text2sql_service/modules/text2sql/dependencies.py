from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.agent.get_embedding_models import OpenRouterEmbedding
from text2sql_service.database import DbSession, get_async_session_factory

from .repositories import QdrantRepository
from .services import ChatService
from .services.chat_stream import ChatServiceFactory

IndexServices = tuple[QdrantRepository, OpenRouterEmbedding, AsyncSession]


@asynccontextmanager
async def _clients() -> AsyncIterator[tuple[QdrantRepository, OpenRouterEmbedding]]:
    index = QdrantRepository()
    embedding = OpenRouterEmbedding()
    try:
        yield index, embedding
    finally:
        await index.close()
        await embedding.close()


async def get_index_services(session: DbSession) -> AsyncIterator[IndexServices]:
    async with _clients() as (index, embedding):
        yield index, embedding, session


def get_chat_service(
    services: Annotated[IndexServices, Depends(get_index_services)],
) -> ChatService:
    index, embedding, session = services
    return ChatService(session, index, embedding)


@asynccontextmanager
async def open_chat_service() -> AsyncIterator[ChatService]:
    async with get_async_session_factory()() as session, _clients() as (index, embedding):
        yield ChatService(session, index, embedding)


def get_chat_service_factory() -> ChatServiceFactory:
    return open_chat_service
