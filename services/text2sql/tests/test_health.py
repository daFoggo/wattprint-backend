import unittest

from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from text2sql_service.database import get_session
from text2sql_service.main import app


class HealthTests(unittest.TestCase):
    def test_health_answers_without_the_service_key(self) -> None:
        engine = create_async_engine("sqlite+aiosqlite://")

        async def database():
            async with AsyncSession(engine) as session:
                yield session

        app.dependency_overrides[get_session] = database
        self.addCleanup(app.dependency_overrides.clear)
        response = TestClient(app).get("/api/v1/health")
        self.assertEqual((response.status_code, response.json()), (200, {"status": "ok"}))
