"""docker-compose.prod.yml overrides every demo default of docker-compose.yml."""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
BASE, PROD = ROOT / "docker-compose.yml", ROOT / "docker-compose.prod.yml"
# a checkout (host, CI) has both; the api container mounts only the code
pytestmark = pytest.mark.skipif(
    not (BASE.exists() and PROD.exists()), reason="no compose files here"
)

# a default that only makes sense on a developer machine: a demo word, the mailpit SMTP settings
# (port 1025, no TLS, no auth) or a 43-character base64 Fernet key
DEMO = re.compile(
    r"\$\{\w+:-(?:[^}]*(?:demo|guest|mailpit|localhost|wattprint\.local)|1025|[\w-]{43}=)\}"
    r"|\$\{SMTP_(?:AUTH|STARTTLS):-false\}",
    re.I,
)


def _load(path: Path) -> dict:
    # compose's !reset and !override tags only change how files merge; the test reads the value
    text = re.sub(r"!(?:reset|override) ?", "", path.read_text(encoding="utf-8"))
    return yaml.safe_load(text)["services"]


def test_every_demo_default_is_overridden():
    base, prod = _load(BASE), _load(PROD)
    missing = [
        f"{svc}.{key}"
        for svc, spec in base.items()
        if not prod.get(svc, {}).get("profiles")  # off in production
        for key, value in (spec.get("environment") or {}).items()
        if DEMO.search(str(value)) and key not in (prod.get(svc, {}).get("environment") or {})
    ]
    assert not missing, f"set in docker-compose.prod.yml: {sorted(missing)}"


def test_secret_overrides_have_no_fallback():
    # ${VAR:-x} in the overlay may carry a public host, never a demo value
    text = PROD.read_text(encoding="utf-8")
    assert not re.search(r"(?i)\$\{\w+:-[^}]*(demo|guest|localhost|mailpit|127\.0\.0\.1)", text)


def test_no_loopback_only_port():
    base, prod = _load(BASE), _load(PROD)
    loopback = [
        svc
        for svc, spec in base.items()
        if not prod.get(svc, {}).get("profiles")
        if any("127.0.0.1" in str(p) for p in spec.get("ports", []))
        and "ports" not in prod.get(svc, {})
    ]
    assert not loopback, f"ports still on 127.0.0.1 in production: {loopback}"
    assert not any("127.0.0.1" in str(p) for spec in prod.values() for p in spec.get("ports") or [])


def test_main_database_is_external():
    prod = _load(PROD)
    assert prod["db"]["profiles"]
    assert prod["api"]["depends_on"] == {"db": None}  # !reset null: api no longer waits for it
    assert ":?" in prod["api"]["environment"]["DATABASE_URL"]
