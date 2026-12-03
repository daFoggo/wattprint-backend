"""Every service that reads CONSENT_ENFORCED is given it by compose."""

from pathlib import Path

import pytest
import yaml

COMPOSE = Path(__file__).resolve().parents[2] / "docker-compose.yml"


# api: weather and the weekly numbers; copilot: wappi and voice; account: who may be mailed
@pytest.mark.parametrize("service", ["api", "account", "copilot"])
def test_service_receives_the_consent_switch(service):
    env = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"][service]["environment"]
    assert env["CONSENT_ENFORCED"] == "${CONSENT_ENFORCED:-false}"
