"""Count what still crosses a service boundary (docs/system/architecture/target.md, section 3,
M0.2).

Targets are the services of the final architecture. Three counters, each a set of pairs:
  fk      ForeignKey("<table>...") in a model whose service does not own the table
  sql     a table name of another service inside a string of a file (raw SQL, text(...))
  import  `app.modules.<m>` imported by a file of another service

Covers services/core/app, services/account/account_service (all account's),
services/copilot/copilot_service, services/notification/notification_service and\nservices/text2sql/text2sql_service.

Usage: python scripts/check_ownership.py [--write-baseline] [root]
Fails when a counter is above scripts/ownership_baseline.json; the goal is 0 at M5.
"""

import json
import re
import sys
from pathlib import Path

# shortcut: names, not a parse of the ORM; a renamed table slips by until this map is edited.
SERVICE_TABLES = {
    "account": (
        "tb_users tb_consent tb_home_member tb_home_invite tb_deletion_saga tb_guest_provision "
    ),
    "notification": ("tb_user_preference tb_notification_log tb_preference tb_notification "),
    "copilot": ("ai_conversation ai_message ai_speech ai_tool_call tb_document tb_chunk "),
    "energy": (
        "tb_home tb_meter tb_device tb_device_alert_rule tb_series tb_reading "
        "tb_device_estimate reading_1d reading_1h reading_5m cat_device_type "
        "cat_metric cat_province tb_bill tb_bill_item tb_tariff_plan "
        "tb_tariff_tier tb_tariff_version tb_expect_hourly tb_expect_model "
        "tb_nilm_model tb_inference_run tb_demo_scenario tb_ingest_batch "
        "tb_ingest_checkpoint tb_alert tb_alert_feedback tb_watch "
        "tb_savings_plan tb_cohort_stat tb_device_cycle tb_forecast_snapshot "
        "tb_home_weather_hourly tb_weather_hourly tb_suggestion "
        "tb_suggestion_feedback tb_savings_measure tb_scope_token tb_erased_home "
    ),
}
TABLE_OWNER = {t: s for s, names in SERVICE_TABLES.items() for t in names.split()}
# tb_outbound_log, tb_idempotency, tb_outbox, tb_processed_message are one table per service in the
# target; no owner, never counted.

# A module is one service unless a file in it belongs to another (see FILE_SERVICE).
MODULE_SERVICE = {
    "home": "energy",
    "energy": "energy",
    "billing": "energy",
    "expect": "energy",
    "ops": "energy",
    "nilm": "energy",
    "insight": "energy",
    "notification": "notification",
    "copilot": "copilot",  # no such module in core now; the checker's test still uses it
}
FILE_SERVICE = {
    "modules/insight/models/model_notification_log.py": "notification",
}
# privacy.py (the outbound log) is energy's once split;
# user_preference.py is the legacy copy of notification's preferences.
SHARED_FILE_SERVICE = {
    "models/privacy.py": "energy",
    "models/user_preference.py": "notification",
}

FK = re.compile(r"ForeignKey\(\s*[\"'](?:public\.)?(\w+)")
IMPORT = re.compile(r"^\s*(?:from|import)\s+app\.modules\.(\w+)", re.M)
# Table names a service owns a copy of in its own database (text2sql's read copy of the export).
OWN_COPIES = {"text2sql": {"reading_1d", "reading_1h", "tb_scope_token"}}
NAME = re.compile(r"\b(" + "|".join(sorted(TABLE_OWNER, key=len, reverse=True)) + r")\b")


def service_of(rel: str) -> str | None:
    for suffix, svc in {**FILE_SERVICE, **SHARED_FILE_SERVICE}.items():
        if rel.endswith(suffix):
            return svc
    m = re.search(r"modules/(\w+)/", rel)
    return MODULE_SERVICE.get(m.group(1)) if m else None


def measure(root: Path, service: str | None = None) -> dict[str, list[str]]:
    """`service`: every file under root belongs to it (a service tree outside core's modules)."""
    found = {"fk": [], "sql": [], "import": []}
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        svc = service or service_of(rel)
        if svc is None:
            continue
        text = path.read_text(encoding="utf-8")
        fks = {t for t in FK.findall(text) if TABLE_OWNER.get(t, svc) != svc}
        found["fk"] += [f"{rel} -> {t}" for t in sorted(fks)]
        own = {t for t in NAME.findall(text) if TABLE_OWNER[t] != svc} - OWN_COPIES.get(svc, set())
        found["sql"] += [f"{rel} -> {t}" for t in sorted(own - fks)]
        for mod in sorted(set(IMPORT.findall(text))):
            if MODULE_SERVICE.get(mod, svc) != svc:
                found["import"].append(f"{rel} -> {mod}")
    return found


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    here = Path(__file__).resolve().parents[1]
    roots = (
        [(Path(args[0]), None)]
        if args
        else [
            (here / "app", None),
            (here.parent / "account" / "account_service", "account"),
            (here.parent / "copilot" / "copilot_service", "copilot"),
            (here.parent / "notification" / "notification_service", "notification"),
            (here.parent / "text2sql" / "text2sql_service", "text2sql"),
        ]
    )
    for root, _ in roots:
        if not root.is_dir():
            sys.exit(f"check_ownership: {root} is not a directory ")
    found = {"fk": [], "sql": [], "import": []}
    for root, svc in roots:
        for k, v in measure(root, svc).items():
            found[k] += v
    counts = {k: len(v) for k, v in found.items()}
    baseline_file = Path(__file__).with_name("ownership_baseline.json")
    if "--write-baseline" in sys.argv:
        baseline_file.write_text(json.dumps(counts, indent=2) + "\n")
    if not baseline_file.exists():
        sys.exit("check_ownership: ownership_baseline.json missing (--write-baseline)")
    base = json.loads(baseline_file.read_text(encoding="utf-8"))
    print(json.dumps(counts), "baseline", json.dumps(base))
    if "--list" in sys.argv:
        print("\n".join(f"{k}: {x}" for k, v in found.items() for x in v))
    worse = [k for k in counts if counts[k] > base[k]]
    print("ownership worse: " + ", ".join(worse) if worse else "ownership ok")
    if lower := [k for k in counts if counts[k] < base[k]]:
        print("lower the baseline for: " + ", ".join(lower) + " (--write-baseline)")
    sys.exit(1 if worse else 0)
