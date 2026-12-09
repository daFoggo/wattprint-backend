"""backup.sh dumps the energy DB through compose, or from DATABASE_URL when `db` is absent."""

import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "deploy" / "backup.sh"
# on Windows the PATH `bash` is WSL's, which cannot run these fakes: use Git Bash
GIT_BASH = Path("C:/Program Files/Git/bin/bash.exe")
BASH = str(GIT_BASH) if GIT_BASH.exists() else shutil.which("bash")
pytestmark = pytest.mark.skipif(not (SCRIPT.exists() and BASH), reason="no deploy/ or bash here")

# fakes of the two programs the script calls; they log their arguments and write a dump body
DOCKER = """#!/bin/sh
echo "docker $*" >> "$LOG"
case "$*" in
  "compose ps -q db") [ -n "$DB_RUNNING" ] && echo abc123 ;;
  *pg_dump*) echo dump ;;
esac
exit 0
"""
PG_DUMP = '#!/bin/sh\necho "pg_dump $*" >> "$LOG"\necho dump\n'


def _run(tmp_path: Path, **env: str) -> tuple[list[str], Path]:
    (tmp_path / "deploy").mkdir()
    shutil.copy(SCRIPT, tmp_path / "deploy" / "backup.sh")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, body in (("docker", DOCKER), ("pg_dump", PG_DUMP)):
        fake = bin_dir / name
        fake.write_text(body)
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "calls.log"
    full = {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "LOG": log.as_posix(),
        "HOME": str(tmp_path),
        **env,
    }
    subprocess.run([BASH, "deploy/backup.sh"], cwd=tmp_path, env=full, check=True, timeout=60)
    sets = [p for p in (tmp_path / "backups").iterdir() if p.is_dir()]
    assert len(sets) == 1 and not sets[0].name.endswith(".partial")
    return log.read_text().splitlines(), sets[0]


def test_external_database_uses_pg_dump_on_database_url(tmp_path):
    calls, out = _run(
        tmp_path, DATABASE_URL="postgresql+asyncpg://own:pw@dbhost:5432/wattprint?ssl=require"
    )
    assert "pg_dump postgresql://own:pw@dbhost:5432/wattprint -Fc" in calls
    assert not any(c.startswith("docker compose exec -T db ") for c in calls)
    assert sorted(p.name for p in out.iterdir()) == [
        "account.dump",
        "copilot.dump",
        "keycloak.dump",
        "notification.dump",
        "text2sql.dump",
        "wattprint.dump",
    ]


def test_compose_db_still_dumped_through_compose(tmp_path):
    calls, out = _run(tmp_path, DB_RUNNING="1", POSTGRES_USER="postgres", POSTGRES_DB="wattprint")
    assert "docker compose exec -T db pg_dump -U postgres -d wattprint -Fc" in calls
    assert not any(c.startswith("pg_dump ") for c in calls)
    assert (out / "wattprint.dump").exists()
