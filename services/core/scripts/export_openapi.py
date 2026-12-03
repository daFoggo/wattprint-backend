"""Write each service's OpenAPI schema to docs/course/soa/api/openapi-<service>.json."""

import importlib
import json
import os
from pathlib import Path

os.environ.setdefault("NOTIFICATION_DATABASE_URL", "postgresql+asyncpg://x:x@localhost/x")

OUT = Path(__file__).resolve().parents[3] / "docs/course/soa/api"
APPS = {
    "energy": "app.main",
    "account": "account_service.main",
    "copilot": "copilot_service.main",
    "notification": "notification_service.main",
}

for name, module in APPS.items():
    schema = importlib.import_module(module).app.openapi()
    path = OUT / f"openapi-{name}.json"
    path.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(name, sum(len(ops) for ops in schema["paths"].values()), "operations")
