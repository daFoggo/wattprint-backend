import os
import subprocess
import sys
from pathlib import Path


def test_the_script_stops_without_copilot_s_own_database_url(tmp_path):
    """In the api container DATABASE_URL is core's database: loading there would reach no one."""
    env = {k: v for k, v in os.environ.items() if k != "COPILOT_SERVICE_DATABASE_URL"}
    proc = subprocess.run(
        [sys.executable, "-m", "scripts.ingest_documents", str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0
    assert "set COPILOT_SERVICE_DATABASE_URL" in proc.stderr
