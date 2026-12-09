"""Counts, per OpenAPI file here, the operations (without /health) and how many declare a 4xx.

Run: uv run python docs/course/soa/api/count_openapi.py
"""

import json
from collections import Counter
from pathlib import Path

METHODS = {"get", "post", "put", "patch", "delete"}

for file in sorted(Path(__file__).parent.glob("openapi-*.json")):
    spec = json.loads(file.read_text(encoding="utf-8"))
    ops = [
        (path, m, o)
        for path, item in spec["paths"].items()
        for m, o in item.items()
        if m in METHODS and not path.endswith("/health")
    ]
    codes = Counter(c for _, _, o in ops for c in o.get("responses", {}) if c.startswith("4"))
    with_4xx = sum(any(c.startswith("4") for c in o.get("responses", {})) for _, _, o in ops)
    print(f"{file.stem}: {len(ops)} operations, {with_4xx} with a 4xx, {dict(sorted(codes.items()))}")
