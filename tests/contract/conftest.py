"""Core fixtures reused as they are (loaded by path), plus the notification test database."""

import asyncio
import importlib.util
import os
from pathlib import Path

_root = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "core_conftest", _root / "services/core/tests/conftest.py"
)
_core = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_core)
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

_core_configure = _core.pytest_configure


def pytest_configure(config):
    _core_configure(config)
    url = os.environ.get("NOTIFICATION_DATABASE_URL")
    if url:
        env = {k: v for k, v in os.environ.items() if not k.endswith("_DB_PASSWORD")}
        asyncio.run(_core._ensure_test_database(url))
        _core._migrate(["alembic", "upgrade", "head"], env, cwd=_root / "services/notification")


@_core.pytest.fixture(autouse=True)
async def clean_notification_db():
    """The notification test database is shared by runs: every test starts empty."""
    from sqlalchemy import text

    from notification_service.database import engine

    async with engine.begin() as c:
        await c.execute(
            text(
                "TRUNCATE tb_notification, tb_preference, tb_processed_message, "
                "tb_outbound_log, tb_idempotency CASCADE"
            )
        )
