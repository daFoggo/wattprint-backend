import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from text2sql_service.common.base_model import Base
from text2sql_service.main import app
from text2sql_service.modules.business_model.models import BusinessDomain
from text2sql_service.modules.database_connection.models import (
    DatabaseConnection,
    DatabaseSchema,
    DatabaseTable,
)
from text2sql_service.modules.metric_management.dependencies import get_metric_service
from text2sql_service.modules.metric_management.services import MetricService

BASE = "/api/v1/metrics"


class MetricManagementApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(dbapi_connection, _connection_record):
            dbapi_connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        with Session(self.engine, expire_on_commit=False) as session:
            connection = DatabaseConnection(
                name="Warehouse", dialect="postgresql", uri_ciphertext="x"
            )
            session.add(connection)
            session.flush()
            schema = DatabaseSchema(connection_id=connection.id, name="public")
            session.add(schema)
            session.flush()
            table = DatabaseTable(schema_id=schema.id, name="orders", table_type="TABLE")
            weather, rain = BusinessDomain(name="Thời tiết"), BusinessDomain(name="Mưa")
            session.add_all([table, weather, rain])
            session.commit()
            self.connection_id, self.table_id = connection.id, table.id
            self.weather_id, self.rain_id = weather.id, rain.id

        def service_dependency():
            with Session(self.engine, expire_on_commit=False) as session:
                yield MetricService(session)

        app.dependency_overrides[get_metric_service] = service_dependency
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        app.dependency_overrides.clear()
        self.engine.dispose()

    def test_manual_crud_and_duplicate_name(self) -> None:
        body = {
            "table_id": str(self.table_id),
            "name": "revenue",
            "expression": "SUM(amount)",
            "label": "Doanh thu",
        }
        created = self.client.post(BASE, json=body)
        self.assertEqual(created.status_code, 201, created.text)
        metric_id = created.json()["id"]
        self.assertEqual(self.client.post(BASE, json=body).status_code, 409)
        listed = self.client.get(BASE, params={"connection_id": str(self.connection_id)})
        self.assertEqual([row["id"] for row in listed.json()], [metric_id])
        changed = self.client.patch(f"{BASE}/{metric_id}", json={"expression": "COUNT(*)"})
        self.assertEqual(changed.status_code, 200, changed.text)
        self.assertEqual(changed.json()["expression"], "COUNT(*)")
        self.assertEqual(
            self.client.patch(f"{BASE}/{metric_id}", json={"name": None}).status_code,
            400,
        )
        self.assertEqual(self.client.delete(f"{BASE}/{metric_id}").status_code, 204)
        self.assertEqual(self.client.get(f"{BASE}/{metric_id}").status_code, 404)

    def test_business_domains(self) -> None:
        created = self.client.post(
            BASE,
            json={
                "table_id": str(self.table_id),
                "name": "rain_total",
                "expression": "SUM(rain_mm)",
                "business_domain_ids": [str(self.weather_id), str(self.rain_id)],
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(
            [domain["name"] for domain in created.json()["business_domains"]], ["Mưa", "Thời tiết"]
        )
        patched = self.client.patch(f"{BASE}/{created.json()['id']}", json={"label": "Tổng mưa"})
        self.assertEqual(len(patched.json()["business_domains"]), 2)
        patched = self.client.patch(
            f"{BASE}/{created.json()['id']}", json={"business_domain_ids": [str(self.rain_id)]}
        )
        self.assertEqual([domain["name"] for domain in patched.json()["business_domains"]], ["Mưa"])
        unknown = self.client.patch(
            f"{BASE}/{created.json()['id']}", json={"business_domain_ids": [str(self.table_id)]}
        )
        self.assertEqual(unknown.status_code, 400)
