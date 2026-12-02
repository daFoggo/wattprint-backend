import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TREES = [
    ROOT / "services/core/app",
    ROOT / "libs/wattprint_common/wattprint_common",
    ROOT / "services/copilot/copilot_service",
]
GATE = {"config.py", "settings.py", "outbound.py"}  # settings.py: copilot's own config
# What reaches outside: an address of its own, or the settings that hold one.
EXTERNAL = re.compile(
    r"https?://(?!localhost|127\.0\.0\.1)[^\s\"'/]+|"
    r"settings\.(?:openrouter_base_url|openweather_base_url|telegram_api_url|"
    r"text2sql_url)\b"
)
# Links shown to people under an answer (sources), never called; chat.py builds no client.
# The notification service sends mail and Telegram itself and keeps its own outbound log.
SHOWN = {
    "services/chat.py": None,
    "services/tools.py": {"https://vanban.chinhphu.vn"},
}


def test_external_addresses_live_only_in_config_and_the_gateway():
    found = set()
    for tree in TREES:
        for p in tree.rglob("*.py"):
            name = str(p.relative_to(tree))
            if name in GATE:
                continue
            for hit in EXTERNAL.findall(p.read_text()):
                allowed = SHOWN.get(name, set())
                if allowed is None or hit in allowed:
                    continue
                found.add((name, hit))
    assert found == set(), "send through wattprint_common.outbound, the one gate"


def test_the_file_of_shown_links_calls_nothing():
    assert "httpx" not in (TREES[2] / "services/chat.py").read_text()
