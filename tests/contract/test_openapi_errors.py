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
        "/api/v1/demo/homes/{key}/guest/mobile",
        "/api/v1/demo/guest/refresh",
        "/api/v1/demo/guest/logout",
        "/api/v1/users/password-reset",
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
            if status.startswith("4"):
                body = answer["content"]["application/json"]["schema"]
                refs = {b["$ref"].rsplit("/", 1)[1] for b in body.get("anyOf", [body])}
                if status != "422":
                    assert refs == {"ErrorBody"}, (method, path, status)
                else:  # a route's own 422 must not hide the validation error shape
                    assert refs & {"HTTPValidationError", "ValidationBody"}, (method, path)
        if path not in APPS[module]:
            assert "401" in op["responses"], (method, path)


def test_codes_sharing_a_status_are_all_listed():
    paths = importlib.import_module("app.main").app.openapi()["paths"]
    answers = paths["/api/v1/homes/current"]["patch"]["responses"]
    assert answers["403"]["description"] == "home_read_only, home_owner_required"
    assert answers["404"]["description"] == "home_not_found"
    assert answers["422"]["description"] == "unknown_province"
