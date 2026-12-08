"""text2sql's OpenAPI (course M3, M5; decisions D7, M9): its business 4xx are declared, and the
committed file is the current export.

Regenerate: `uv run --group text2sql python services/core/scripts/export_openapi.py text2sql`."""

import json
from pathlib import Path

import pytest

from text2sql_service.main import app

COMMITTED = Path(__file__).resolve().parents[3] / "docs/course/soa/api/openapi-text2sql.json"
SCHEMA = app.openapi()
OPS = [(m, p, op) for p, ops in SCHEMA["paths"].items() for m, op in ops.items()]
BUSINESS_4XX = {"400", "404", "409"}


def test_it_has_many_endpoints_and_business_4xx():
    assert len([1 for _, p, _ in OPS if not p.endswith("/health")]) >= 4
    assert any(BUSINESS_4XX & set(op["responses"]) for _, _, op in OPS)


@pytest.mark.parametrize(("method", "path", "op"), [o for o in OPS if not o[1].endswith("/health")])
def test_every_operation_declares_the_shared_errors_as_error_bodies(method, path, op):
    answers = op["responses"]
    assert {"401", "422", "503"} <= set(answers), (method, path)
    for status, answer in answers.items():
        if status[0] in "45":
            ref = answer["content"]["application/json"]["schema"]["$ref"]
            assert ref.endswith("/ErrorBody"), (method, path, status)


def test_specific_routes_declare_their_own_errors():
    paths = SCHEMA["paths"]
    chat = paths["/api/v1/text2sql/chat"]["post"]["responses"]
    assert "text2sql_agent_unavailable" in chat["503"]["description"]
    assert "text2sql_claim_rejected" in chat["401"]["description"]
    sync = paths["/api/v1/database-connections/{connection_id}/sync"]["post"]["responses"]
    assert "source_database_unavailable" in sync["503"]["description"]
    assert set(paths["/api/v1/metrics/{metric_id}"]["get"]["responses"]) >= {"404"}


def test_the_committed_openapi_file_is_the_current_export():
    if not COMMITTED.exists():
        pytest.skip("docs/ is not in this checkout")
    assert json.loads(COMMITTED.read_text(encoding="utf-8")) == json.loads(
        json.dumps(SCHEMA, ensure_ascii=False)
    )
