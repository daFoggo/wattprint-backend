"""`docker compose up` needs no .env: compose carries .env.example's demo values as defaults."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "docker-compose.yml"
EXAMPLE = ROOT / ".env.example"
# a checkout (host, CI) has both; the api container mounts only the code
pytestmark = pytest.mark.skipif(
    not (COMPOSE.exists() and EXAMPLE.exists()), reason="no docker-compose.yml or .env.example here"
)


def _example() -> dict[str, str]:
    pairs = (
        line.partition("=")
        for line in EXAMPLE.read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    )
    return {k: v for k, _, v in pairs}


def test_compose_defaults_equal_the_example():
    example, compose = _example(), COMPOSE.read_text(encoding="utf-8")
    drift = {
        f"{var}: compose {default!r} != example {example[var]!r}"
        for var, default in re.findall(r"\$\{(\w+):-([^}]+)\}", compose)
        if example.get(var) and example[var] != default
    }
    assert not drift, sorted(drift)


def test_demo_compose_has_no_required_variable():
    # a variable that aborts compose when unset is for docker-compose.prod.yml, not the demo
    assert ":?" not in COMPOSE.read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["WATTPRINT_ADMIN_PASSWORD", "DEMO_PASSWORD"])
def test_demo_passwords_pass_the_realm_policy(name):
    value = _example()[name]
    assert len(value) >= 12
    assert re.search(r"[a-z]", value) and re.search(r"[A-Z]", value)
    assert re.search(r"\d", value) and re.search(r"[^A-Za-z0-9]", value)
