import subprocess
import sys
from pathlib import Path


def test_importing_database_configures_shared_runtime():
    # workers (insight, nilm, replay) never import app.main but need runtime.session_factory
    code = (
        "import app.database as d; from wattprint_common import runtime;"
        "assert runtime.session_factory is d.SessionLocal and runtime.settings is not None"
    )
    subprocess.run([sys.executable, "-c", code], check=True, cwd=Path(__file__).parents[1])
