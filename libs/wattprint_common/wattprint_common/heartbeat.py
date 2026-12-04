"""A worker has no port to probe: it touches a file each time round, compose checks its age."""

import tempfile
from pathlib import Path

PATH = Path(tempfile.gettempdir()) / "heartbeat"


def beat() -> None:
    PATH.touch()
