import unittest
from types import SimpleNamespace
from uuid import uuid4

from text2sql_service.model_registry import register_all_models
from text2sql_service.modules.text2sql.services.topic_search_service import (
    TopicSearchService,
)
from text2sql_service.modules.text2sql.utils.exceptions import (
    Text2SqlConnectionNotFoundError,
    Text2SqlInvalidRequestError,
)

register_all_models()


def point(entity_id, text, table_id=None, score=1.0, **payload):
    return {
        "score": score,
        "payload": {
            "entity_id": str(entity_id),
            "table_id": str(table_id) if table_id else None,
            "text": text,
            "name": payload.pop("name", text),
            "display_name": payload.pop("display_name", text),
            **payload,
        },
    }


class RecordingIndex:
    def __init__(self, points=None):
        self.points = points or []
        self.calls = []

    async def search(
        self,
        question,
        vector,
        connection_id,
        topic,
        limit,
    ):
        self.calls.append({"topic": topic, "limit": limit, "connection_id": connection_id})
        return list(self.points)


class FakeEmbedding:
    async def embed(self, texts):
        return [[0.1] * 4 for _ in texts]


class ConnectionSession:
    async def get(self, model, entity_id):
        return SimpleNamespace(id=entity_id)


class MissingConnectionSession:
    async def get(self, model, entity_id):
        return None


class TopicSearchTests(unittest.IsolatedAsyncioTestCase):
    def service(self, index, session=None):
        return TopicSearchService(session or ConnectionSession(), index, FakeEmbedding())

    async def test_searches_the_requested_topic_inside_the_connection(self) -> None:
        connection_id, first, second = uuid4(), uuid4(), uuid4()
        index = RecordingIndex(
            [point(first, "Bảng A", score=0.9), point(second, "Bảng B", score=0.5)]
        )
        outcome = await self.service(index).search(connection_id, "table", "câu hỏi", 5)
        self.assertEqual([hit.entity_id for hit in outcome.hits], [first, second])
        self.assertEqual(
            (index.calls[0]["topic"], index.calls[0]["connection_id"]),
            ("table", str(connection_id)),
        )

    async def test_k_limits_results_and_the_query(self) -> None:
        index = RecordingIndex([point(uuid4(), f"t{n}") for n in range(5)])
        outcome = await self.service(index).search(uuid4(), "glossary", "q", 2)
        self.assertEqual(len(outcome.hits), 2)
        self.assertEqual(index.calls[0]["limit"], 2)

    async def test_unknown_topic_and_missing_connection_are_rejected(self) -> None:
        with self.assertRaises(Text2SqlInvalidRequestError):
            await self.service(RecordingIndex()).search(uuid4(), "bogus", "q", 3)
        with self.assertRaises(Text2SqlConnectionNotFoundError):
            await self.service(RecordingIndex(), MissingConnectionSession()).search(
                uuid4(), "table", "q", 3
            )


if __name__ == "__main__":
    unittest.main()
