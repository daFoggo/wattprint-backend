import unittest
import uuid
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from pydantic import SecretStr

from text2sql_service import analytics_setup
from text2sql_service.modules.text2sql.api import TOPICS
from text2sql_service.settings import settings


class SetupTests(unittest.IsolatedAsyncioTestCase):
    async def test_a_new_connection_is_queued_for_indexing(self) -> None:
        summary = SimpleNamespace(id=uuid.uuid4())

        @asynccontextmanager
        async def begin():
            yield Mock(execute=AsyncMock(return_value=Mock()), exec_driver_sql=AsyncMock())

        owner = Mock(begin=begin, dispose=AsyncMock())
        session = MagicMock(commit=AsyncMock())
        factory = MagicMock()
        factory.return_value.__aenter__.return_value = session
        queue = Mock(enqueue=AsyncMock())
        names = {
            "create_async_engine": Mock(return_value=owner),
            "get_async_session_factory": Mock(return_value=factory),
            "get_async_engine": Mock(return_value=Mock(dispose=AsyncMock())),
            "DatabaseConnectionRepository": Mock(
                return_value=Mock(read_by_name=AsyncMock(return_value=None))
            ),
            "ConnectionService": Mock(return_value=Mock(register=AsyncMock(return_value=summary))),
            "MetadataService": Mock(
                return_value=Mock(sync=AsyncMock(return_value=Mock(table_count=1, column_count=1)))
            ),
            "IngestionJobRepository": Mock(return_value=queue),
        }
        url = "postgresql+asyncpg://u:p@localhost/text2sql"
        with (
            patch.multiple(analytics_setup, **names),
            patch.object(settings, "analytics_ro_password", SecretStr("x")),
            patch.object(type(settings), "require_database_url", lambda self: url),
        ):
            await analytics_setup.setup()
        queue.enqueue.assert_awaited_once_with([summary.id], TOPICS)
