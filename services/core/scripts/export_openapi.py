"""Write each service's OpenAPI schema to docs/course/soa/api/openapi-<service>.json.

`uv run python services/core/scripts/export_openapi.py` writes the four core-venv services;
`uv run --group text2sql python services/core/scripts/export_openapi.py text2sql` writes text2sql
(its group conflicts with the default venv, so it is a separate run; `uv sync` restores the venv).
"""

import importlib
import json
import os
import sys
from pathlib import Path

# The committed files carry the default issuer, not this machine's .env.
os.environ.setdefault("KEYCLOAK_ISSUER", "http://localhost:21095/realms/wattprint")
os.environ.setdefault("NOTIFICATION_DATABASE_URL", "postgresql+asyncpg://x:x@localhost/x")

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/course/soa/api"
# Same import roots as pytest's `pythonpath` (pyproject.toml), so it runs from any directory.
sys.path[:0] = [
    str(ROOT / "services" / s) for s in ("core", "account", "copilot", "notification", "text2sql")
]
APPS = {
    "energy": "app.main",
    "account": "account_service.main",
    "copilot": "copilot_service.main",
    "notification": "notification_service.main",
}

if sys.argv[1:] == ["text2sql"]:
    os.environ.setdefault("ALLOW_INSECURE_DEV", "1")
    APPS = {"text2sql": "text2sql_service.main"}

for name, module in APPS.items():
    schema = importlib.import_module(module).app.openapi()
    path = OUT / f"openapi-{name}.json"
    path.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(name, sum(len(ops) for ops in schema["paths"].values()), "operations")
