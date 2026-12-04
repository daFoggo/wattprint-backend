import re
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import SecretStr

from text2sql_service.dependencies import check_service_key_configured
from text2sql_service.main import app
from text2sql_service.modules.text2sql.schemas import ChatIn
from text2sql_service.settings import settings

KEY = "k" * 40
CONNECTION_ID = uuid4()


def guarded_routes() -> list[tuple[str, str]]:
    found = []
    for template, operations in app.openapi()["paths"].items():
        if template == "/api/v1/health":
            continue
        path = re.sub(r"\{[^}]+\}", str(uuid4()), template)
        found.extend((method.upper(), path) for method in operations)
    return found


class ServiceKeyTests(unittest.TestCase):
    def setUp(self) -> None:
        for name, value in (
            ("text2sql_service_key", SecretStr(KEY)),
            ("allow_insecure_dev", False),
        ):
            patcher = patch.object(settings, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_there_are_many_guarded_routes(self) -> None:
        self.assertGreater(len(guarded_routes()), 60)

    def test_every_route_rejects_a_request_without_the_key(self) -> None:
        for method, path in guarded_routes():
            with self.subTest(method=method, path=path):
                self.assertEqual(self.client.request(method, path).status_code, 401)

    def test_every_route_rejects_a_wrong_key(self) -> None:
        for method, path in guarded_routes():
            with self.subTest(method=method, path=path):
                response = self.client.request(method, path, headers={"X-Service-Key": "x" * 40})
                self.assertEqual(response.status_code, 401)

    def test_a_non_ascii_key_is_a_401_not_a_500(self) -> None:
        response = self.client.post(
            "/api/v1/text2sql/chat", json={}, headers={"X-Service-Key": "khóa".encode()}
        )
        self.assertEqual(response.status_code, 401)

    def test_the_right_key_passes_auth(self) -> None:
        response = self.client.post(
            "/api/v1/text2sql/chat", json={}, headers={"X-Service-Key": KEY}
        )
        self.assertEqual(response.status_code, 422)  # past auth, rejected by validation

    def test_unset_key_refuses_requests_outside_the_dev_flag(self) -> None:
        with patch.object(settings, "text2sql_service_key", SecretStr("")):
            self.assertEqual(self.client.get("/api/v1/text2sql/chart-types").status_code, 503)
            self.assertEqual(self.client.post("/api/v1/text2sql/chat", json={}).status_code, 503)
            with patch.object(settings, "allow_insecure_dev", True):
                self.assertEqual(
                    self.client.post("/api/v1/text2sql/chat", json={}).status_code, 422
                )

    def test_startup_refuses_an_empty_key_outside_the_dev_flag(self) -> None:
        check_service_key_configured()
        with patch.object(settings, "text2sql_service_key", SecretStr("")):
            with self.assertRaises(RuntimeError):
                check_service_key_configured()
            with patch.object(settings, "allow_insecure_dev", True):
                check_service_key_configured()


class ScopedIdentityTests(unittest.TestCase):
    def body(self, **extra) -> dict:
        return {
            "connection_id": str(CONNECTION_ID),
            "question": "kWh?",
            "user_id": "victim",
            **extra,
        }

    def test_user_id_is_ignored_when_a_claim_names_the_caller(self) -> None:
        self.assertIsNone(ChatIn(**self.body(claim="a.b")).user_id)

    def test_unscoped_call_keeps_its_user_id(self) -> None:
        self.assertEqual(ChatIn(**self.body()).user_id, "victim")


if __name__ == "__main__":
    unittest.main()
