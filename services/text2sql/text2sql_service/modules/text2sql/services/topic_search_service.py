import logging
from dataclasses import dataclass, field, replace
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.agent.get_embedding_models import OpenRouterEmbedding
from text2sql_service.modules.database_connection.api import (
    DatabaseConnection,
)
from text2sql_service.settings import settings

from ..repositories.qdrant_repository import QdrantRepository
from ..utils.exceptions import (
    Text2SqlConnectionNotFoundError,
    Text2SqlInvalidRequestError,
    Text2SqlRerankUnavailableError,
)
from ..utils.topics import TOPICS
from .reranker import Reranker

logger = logging.getLogger("text2sql.topic_search")


@dataclass(frozen=True)
class TopicHit:
    entity_id: UUID
    table_id: UUID | None
    name: str
    display_name: str
    text: str
    score: float
    rerank_score: float | None = None
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TopicSearchOutcome:
    hits: list[TopicHit]
    reranked: bool = False
    rerank_error: str | None = None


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
        reranker: Reranker | None = None,
        vector: list[float] | None = None,
    ) -> TopicSearchOutcome:
        if topic not in TOPICS:
            raise Text2SqlInvalidRequestError(f"Topic không hợp lệ: {topic}.")
        if await self.session.get(DatabaseConnection, connection_id) is None:
            raise Text2SqlConnectionNotFoundError()
        vector = vector or (await self.embedding.embed([question]))[0]
        pool = max(k, settings.text2sql_rerank_pool) if reranker is not None else k
        points = await self.index.search(question, vector, str(connection_id), topic, pool)
        hits = [_hit(point) for point in points]
        if reranker is None or not hits:
            return TopicSearchOutcome(hits=hits[:k])
        try:
            scores = await reranker.rerank(question, [hit.text for hit in hits], topic)
        except Text2SqlRerankUnavailableError as error:
            logger.warning("Rerank %s lỗi, dùng thứ tự gốc: %s", topic, error.code)
            return TopicSearchOutcome(hits=hits[:k], rerank_error=error.code)
        rescored = [
            replace(hit, rerank_score=round(score, 6))
            for hit, score in zip(hits, scores, strict=True)
        ]
        order = {hit.entity_id: position for position, hit in enumerate(hits)}
        rescored.sort(key=lambda hit: (-(hit.rerank_score or 0.0), order[hit.entity_id]))
        return TopicSearchOutcome(hits=rescored[:k], reranked=True)
