"""text2sql is a service of this compose project: its callers use its name, never the host."""

from pathlib import Path

from app.config import Settings as CoreSettings
from copilot_service.settings import Settings as CopilotSettings

COMPOSE = Path(__file__).parents[2] / "docker-compose.yml"


def test_callers_default_to_the_text2sql_container():
    for settings in (CoreSettings, CopilotSettings):
        assert settings.model_fields["text2sql_url"].default == "http://text2sql:11093"


def test_compose_runs_text2sql_itself():
    compose = COMPOSE.read_text(encoding="utf-8")
    assert "host.docker.internal" not in compose
    for service in ("text2sql-db", "qdrant", "text2sql", "text2sql-worker"):
        assert f"\n  {service}:\n" in compose
