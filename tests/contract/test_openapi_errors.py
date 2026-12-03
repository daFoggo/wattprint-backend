"""Every route that needs an identity documents its 4xx answers with ErrorBody (target.md 7.1)."""

import importlib

import pytest

# (module of the app, routes that may answer no 401: public, or signed with the dashboard's secret)
APPS = {
    "app.main": {"/api/v1/health", "/api/v1/homes/provinces"},
    "account_service.main": {
        "/api/v1/health",
        "/api/v1/demo/homes",
        "/api/v1/demo/homes/{key}/guest",
    },
    "copilot_service.main": {"/api/v1/health"},
    "notification_service.main": {"/api/v1/health"},
}


@pytest.mark.parametrize("module", APPS)
def test_routes_document_their_4xx(module):
    schema = importlib.import_module(module).app.openapi()
    operations = [
        (path, method, op) for path, ops in schema["paths"].items() for method, op in ops.items()
    ]
    assert operations
    for path, method, op in operations:
        for status, answer in op["responses"].items():
            if status.startswith("4") and status != "422":
                ref = answer["content"]["application/json"]["schema"]["$ref"]
                assert ref.endswith("/ErrorBody"), (method, path, status)
        if path not in APPS[module]:
            assert "401" in op["responses"], (method, path)
