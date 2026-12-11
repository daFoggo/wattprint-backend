"""account-admin-client.sh --write-env stores the secret before any compose call needs it."""

import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "keycloak" / "scripts" / "account-admin-client.sh"
GIT_BASH = Path("C:/Program Files/Git/bin/bash.exe")
BASH = str(GIT_BASH) if GIT_BASH.exists() else shutil.which("bash")
pytestmark = pytest.mark.skipif(not (SCRIPT.exists() and BASH), reason="no keycloak/ or bash here")

# like docker-compose.prod.yml: compose refuses every command while .env lacks the secret
DOCKER = """#!/bin/sh
if ! grep -q '^ACCOUNT_ADMIN_CLIENT_SECRET=.' .env; then
  echo "required variable ACCOUNT_ADMIN_CLIENT_SECRET is missing" >&2
  exit 1
fi
echo "docker $*" >> "$LOG"
case "$*" in
  *"-f -"*) cat > /dev/null ;;
  *"get users/profile"*) echo '{"attributes": []}' ;;
esac
exit 0
"""


def test_write_env_generates_the_secret_before_calling_compose(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "docker"
    fake.write_text(DOCKER)
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    (tmp_path / ".env").write_text("KEYCLOAK_ADMIN_PASSWORD=pw\n")
    log = tmp_path / "calls.log"
    env = {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "LOG": log.as_posix(),
        "HOME": str(tmp_path),
    }

    out = subprocess.run(
        [BASH, str(SCRIPT), "--write-env"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert out.returncode == 0, out.stderr
    secret = [
        ln
        for ln in (tmp_path / ".env").read_text().splitlines()
        if ln.startswith("ACCOUNT_ADMIN_CLIENT_SECRET=")
    ]
    assert len(secret) == 1 and len(secret[0].split("=", 1)[1]) == 64
    assert secret[0].split("=", 1)[1] not in out.stdout + out.stderr
    assert any("create clients" in c for c in log.read_text().splitlines())
