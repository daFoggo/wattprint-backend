"""Fail on a cross-boundary import (README, Layout):
- core and text2sql modules reach each other only through `api.py`;
- text2sql's agent/ (prompts and model clients) imports no text2sql module;
- libs/wattprint_common imports neither `app` nor `notification_service`;
- services/notification imports no `app`; services/core imports no `notification_service`;
- services/account imports no `app` or `notification_service`; core and notification import no
  `account_service`;
- services/copilot imports no `app`, `notification_service` or `account_service`; the other trees
  import no `copilot_service`; only services/text2sql imports `text2sql_service`.
tests/contract may import both services.

Usage: python services/core/scripts/check_boundaries.py [file ...]   (no files: every tree)
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
# package whose modules/ talk through api.py -> its import pattern
MODULAR = {
    package: re.compile(
        rf"^\s*(?:from|import)\s+{re.escape(dotted)}\.modules(?:\.(\w+))?(?:\.(\w+))?"
    )
    for package, dotted in (
        ("services/core/app", "app"),
        ("services/text2sql/text2sql_service", "text2sql_service"),
    )
}
# tree (relative to repo root) -> top-level packages it must not import
FORBIDDEN = {
    "libs/wattprint_common": (
        "app",
        "notification_service",
        "account_service",
        "copilot_service",
        "text2sql_service",
    ),
    "services/notification": ("app", "account_service", "copilot_service", "text2sql_service"),
    "services/core": (
        "notification_service",
        "account_service",
        "copilot_service",
        "text2sql_service",
    ),
    "services/account": ("app", "notification_service", "copilot_service", "text2sql_service"),
    "services/copilot": ("app", "notification_service", "account_service", "text2sql_service"),
    "services/text2sql": ("app", "notification_service", "account_service", "copilot_service"),
}
# shortcut: the manual Wappi eval harness reads both services (ground truth from energy's modules,
# answers from copilot's); rebuild it over HTTP, then drop this exemption.
EXEMPT = {"services/core/scripts/eval_wappi.py", "services/core/scripts/wappi_eval.py"}


def owner(path: Path) -> str | None:
    parts = path.as_posix().split("/")
    return parts[parts.index("modules") + 1] if "modules" in parts[:-1] else None


def cross_service(path: Path) -> list[str]:
    rel = path.resolve().relative_to(ROOT).as_posix()
    if rel in EXEMPT:
        return []
    banned = next((b for tree, b in FORBIDDEN.items() if rel.startswith(tree + "/")), ())
    found = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = re.match(r"\s*(?:from|import)\s+(\w+)", line)
        if m and m.group(1) in banned:
            found.append(f"{path}:{n}: {rel.split('/')[1]} must not import {m.group(1)}")
    return found


def violations(path: Path) -> list[str]:
    own = owner(path)
    found = cross_service(path)
    rel = path.resolve().relative_to(ROOT).as_posix()
    if rel.startswith("services/text2sql/text2sql_service/agent/"):
        found += [
            f"{path}:{n}: agent/ must not import modules/"
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
            if re.match(r"\s*(?:from|import)\s+text2sql_service\.modules", line)
        ]
    # the api.py rule covers the service packages only; their tests and scripts may reach in
    pattern = next((p for package, p in MODULAR.items() if rel.startswith(package + "/")), None)
    if pattern is None:
        return found
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = pattern.match(line)
        if m and m.group(1) != own and m.group(2) != "api":
            found.append(f"{path}:{n}: import {m.group(1) or 'modules'} through its api.py")
    return found


if __name__ == "__main__":
    trees = [ROOT / t for t in FORBIDDEN]
    args = list(map(Path, sys.argv[1:]))
    files = (
        [a for a in args if any(a.resolve().is_relative_to(t) for t in trees)]
        if args
        else [f for t in trees for f in t.rglob("*.py")]
    )
    errors = [v for f in files for v in violations(f)]
    print("\n".join(errors) or "module boundaries ok")
    sys.exit(1 if errors else 0)
