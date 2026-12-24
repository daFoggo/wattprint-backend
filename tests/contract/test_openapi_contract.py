"""What each service promises in OpenAPI (course M3, M5; decisions D7): enough endpoints, a business
4xx, 503 and 504 where a route's answer depends on another service, and the committed files equal
what the apps export.

Regenerate: `uv run python services/core/scripts/export_openapi.py` (text2sql has its own run, see
services/text2sql/tests/test_openapi_contract.py)."""

import importlib
import json
from pathlib import Path

import pytest

APPS = {
    "energy": "app.main",
    "account": "account_service.main",
    "copilot": "copilot_service.main",
    "notification": "notification_service.main",
}
API_DIR = Path(__file__).resolve().parents[2] / "docs/course/soa/api"
BUSINESS_4XX = {"400", "403", "404", "409", "429"}

# Routes whose answer waits on a service called through ServiceClient: both 503 (down, breaker
# open) and 504 (slow). Energy has none: it asks account for the member's detail but fails closed
# (membership.py) and answers text2sql failures inside the tool result, so neither reaches HTTP.
CALLS_SERVICE = {
    "account": [
        ("post", "/api/v1/homes/invites/accept"),  # energy
        ("post", "/api/v1/demo/homes/{key}/view"),  # energy
    ],
    "notification": [("post", "/api/v1/notifications/test")],  # account
}
# Routes that call Keycloak or the voice provider: a down callee is 503, and nothing times out
# into a 504 (the route owns its timeout and reports it as unavailable).
CALLS_PROVIDER = {
    "account": [
        ("post", "/api/v1/demo/homes/{key}/guest"),
        ("post", "/api/v1/demo/homes/{key}/guest/mobile"),
        ("post", "/api/v1/demo/guest/refresh"),
        ("post", "/api/v1/demo/guest/logout"),
        ("get", "/api/v1/users/me"),  # the identity provider's keys, outside the gateway
        ("get", "/api/v1/users/me/account"),
        ("patch", "/api/v1/users/me"),
        ("get", "/api/v1/users/me/sessions"),
        ("delete", "/api/v1/users/me/sessions/{session_id}"),
        ("post", "/api/v1/users/me/sessions/sign-out-others"),
        ("post", "/api/v1/users/me/step-up"),
        ("put", "/api/v1/users/me/password"),
        ("post", "/api/v1/users/me/email"),
        ("post", "/api/v1/users/me/email/confirm"),
        ("delete", "/api/v1/users/me/identities/google"),
        ("delete", "/api/v1/users/me/totp"),
    ],
    "copilot": [
        ("post", "/api/v1/copilot/voice/transcribe"),
        ("get", "/api/v1/copilot/messages/{message_id}/speech"),
    ],
}


def _schema(name):
    return importlib.import_module(APPS[name]).app.openapi()


def _ops(schema):
    return [(m, p, op) for p, ops in schema["paths"].items() for m, op in ops.items()]


@pytest.mark.parametrize("name", APPS)
def test_a_service_has_four_endpoints_and_a_business_4xx(name):
    ops = [(m, p, op) for m, p, op in _ops(_schema(name)) if not p.endswith("/health")]
    assert len(ops) >= 4
    assert any(BUSINESS_4XX & set(op["responses"]) for _, _, op in ops)


@pytest.mark.parametrize(
    ("name", "method", "path"), [(n, m, p) for n, rs in CALLS_SERVICE.items() for m, p in rs]
)
def test_a_route_that_calls_a_service_declares_503_and_504(name, method, path):
    answers = _schema(name)["paths"][path][method]["responses"]
    assert {"503", "504"} <= set(answers)
    assert answers["503"]["content"]["application/json"]["schema"]["$ref"].endswith("ErrorBody")
    assert answers["504"]["content"]["application/json"]["schema"]["$ref"].endswith("ErrorBody")


@pytest.mark.parametrize(
    ("name", "method", "path"), [(n, m, p) for n, rs in CALLS_PROVIDER.items() for m, p in rs]
)
def test_a_route_that_calls_a_provider_declares_503(name, method, path):
    assert "503" in _schema(name)["paths"][path][method]["responses"]


@pytest.mark.parametrize("name", APPS)
def test_the_committed_openapi_file_is_the_current_export(name):
    committed = API_DIR / f"openapi-{name}.json"
    if not committed.exists():  # the api image carries services and tests, not docs
        pytest.skip("docs/ is not in this checkout")
    schema = json.dumps(_schema(name), ensure_ascii=False)
    if name == "account":  # its login URLs follow this machine's .env; the file has the default
        from account_service.settings import Settings, settings

        default = Settings.model_fields["keycloak_issuer"].default
        schema = schema.replace(settings.keycloak_issuer, default)
    assert json.loads(committed.read_text(encoding="utf-8")) == json.loads(schema)
