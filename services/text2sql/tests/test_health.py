import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from text2sql_service.database import get_database
from text2sql_service.main import app


class HealthTests(unittest.TestCase):
    def test_health_answers_without_the_service_key(self) -> None:
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )

        def database():
            with Session(engine) as session:
                yield session

        app.dependency_overrides[get_database] = database
        self.addCleanup(app.dependency_overrides.clear)
        self.addCleanup(engine.dispose)
        response = TestClient(app).get("/api/v1/health")
        self.assertEqual((response.status_code, response.json()), (200, {"status": "ok"}))
