from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.agent.get_embedding_models import OpenRouterEmbedding
from text2sql_service.modules.database_connection.api import (
    DatabaseConnection,
)

from ..repositories.qdrant_repository import QdrantRepository
from ..utils.exceptions import (
    Text2SqlConnectionNotFoundError,
    Text2SqlInvalidRequestError,
)
from ..utils.topics import TOPICS


@dataclass(frozen=True)
class TopicHit:
    entity_id: UUID
    table_id: UUID | None
    name: str
    display_name: str
    text: str
    score: float
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TopicSearchOutcome:
    hits: list[TopicHit]


def _hit(point: dict[str, Any]) -> TopicHit:
    payload = point["payload"]
    table_id = payload.get("table_id")
    return TopicHit(
        entity_id=UUID(payload["entity_id"]),
        table_id=UUID(table_id) if table_id else None,
        name=payload.get("name", ""),
        display_name=payload.get("display_name", payload.get("name", "")),
        text=payload.get("text", ""),
        score=round(float(point.get("score", 0.0)), 6),
        payload=payload,
    )


class TopicSearchService:
    def __init__(
        self, session: AsyncSession, index: QdrantRepository, embedding: OpenRouterEmbedding
    ) -> None:
        self.session = session
        self.index = index
        self.embedding = embedding

    async def search(
        self,
        connection_id: UUID,
        topic: str,
        question: str,
        k: int = 5,
        vector: list[float] | None = None,
    ) -> TopicSearchOutcome:
        if topic not in TOPICS:
            raise Text2SqlInvalidRequestError(f"Topic không hợp lệ: {topic}.")
        if await self.session.get(DatabaseConnection, connection_id) is None:
            raise Text2SqlConnectionNotFoundError()
        vector = vector or (await self.embedding.embed([question]))[0]
        points = await self.index.search(question, vector, str(connection_id), topic, k)
        return TopicSearchOutcome(hits=[_hit(point) for point in points][:k])
