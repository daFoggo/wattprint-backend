import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location(
    "check_boundaries", ROOT / "services/core/scripts/check_boundaries.py"
)
cb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cb)


def test_cross_service_imports_are_flagged(tmp_path, monkeypatch):
    for tree, bad, ok in [
        ("libs/wattprint_common/x.py", "from app.core import y", "import wattprint_common"),
        ("services/notification/x.py", "import app", "from notification_service.main import app"),
        ("services/core/app/x.py", "from notification_service import s", "from app import y"),
        ("services/core/app/x.py", "import account_service", "from app import y"),
        ("services/account/x.py", "from app.modules import m", "import account_service"),
    ]:
        f = ROOT / tree
        for text, flagged in ((bad, True), (ok, False)):
            monkeypatch.setattr(Path, "read_text", lambda self, text=text, **k: text)
            assert bool(cb.cross_service(f)) is flagged, tree


def test_repo_is_clean():
    assert not [
        v for t in cb.FORBIDDEN for f in (ROOT / t).rglob("*.py") for v in cb.cross_service(f)
    ]
