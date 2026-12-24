import logging
import time
from collections.abc import Iterable
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError, DBAPIError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from text2sql_service.agent.tool_agent import ToolError
from text2sql_service.database import async_url
from text2sql_service.modules.database_connection.api import (
    DatabaseConnection,
)
from text2sql_service.settings import settings

from ..utils.exceptions import (
    Text2SqlConnectionNotFoundError,
    Text2SqlInvalidRequestError,
    Text2SqlQueryFailedError,
)

logger = logging.getLogger("text2sql.query")

CONNECT_TIMEOUT_SECONDS = 5
LOCK_TIMEOUT_MS = 3000
QUERY_CANCELED = "57014"
CONNECTION_ERROR_CLASS = "08"
# The Wattprint copilot's scope token: the one home its copilot_ro views may show (they read the
# setting app.copilot_token). Set per request by the chat routes; None leaves the setting unset.
SCOPE_TOKEN: ContextVar[str | None] = ContextVar("scope_token", default=None)


@dataclass(frozen=True)
class QueryRows:
    columns: list[str]
    rows: list[tuple[Any, ...]]
    truncated: bool
    elapsed_ms: int


def _local(value: Any, zone: ZoneInfo) -> Any:
    if isinstance(value, list):  # array_agg
        return [_local(item, zone) for item in value]
    if isinstance(value, datetime) and value.tzinfo:
        try:
            return value.astimezone(zone)
        except OverflowError:  # a "never ends" date at the edge of the calendar
            return value
    return value


def local_row(row: Iterable[Any]) -> tuple[Any, ...]:
    """asyncpg returns timestamptz in UTC whatever the session's TimeZone: put it back in ours."""
    zone = ZoneInfo(settings.text2sql_timezone)
    return tuple(_local(value, zone) for value in row)


async def source_url(session: AsyncSession, connection_id: UUID) -> URL:
    connection = await session.get(DatabaseConnection, connection_id)
    if connection is None:
        raise Text2SqlConnectionNotFoundError()
    if not connection.is_active:
        raise Text2SqlInvalidRequestError("Connection đang tạm dừng nên chưa thể truy vấn.")
    try:
        key = settings.require_connection_encryption_key()
        return make_url(
            Fernet(key.encode()).decrypt(connection.uri_ciphertext.encode()).decode("utf-8")
        )
    except (InvalidToken, UnicodeError, ValueError, ArgumentError, RuntimeError) as error:
        logger.warning("Không giải mã được URI của connection: %s", type(error).__name__)
        raise Text2SqlQueryFailedError() from None


def _database_message(error: DBAPIError) -> str:
    # SQLAlchemy wraps the asyncpg error; the server's own message and hint are on the cause.
    cause = getattr(error.orig, "__cause__", None)
    message = getattr(cause, "message", None) or str(error.orig).splitlines()[0]
    hint = getattr(cause, "hint", None)
    return f"{message} (gợi ý: {hint})" if hint else message


def _unreachable(error: BaseException) -> Text2SqlQueryFailedError:
    logger.warning("Không kết nối được database nguồn: %s", type(error).__name__)
    return Text2SqlQueryFailedError()


async def run_read_only(url: URL, sql: str, max_rows: int, timeout_seconds: int) -> QueryRows:
    timeout_ms = timeout_seconds * 1000
    engine = create_async_engine(
        async_url(url),
        poolclass=NullPool,
        connect_args={
            "timeout": CONNECT_TIMEOUT_SECONDS,
            "server_settings": {
                "default_transaction_read_only": "on",
                "statement_timeout": str(timeout_ms),
                "lock_timeout": str(LOCK_TIMEOUT_MS),
                "idle_in_transaction_session_timeout": str(timeout_ms),
                "TimeZone": settings.text2sql_timezone,
                "application_name": "wattprint-text2sql",
            },
        },
    )
    started = time.monotonic()
    try:
        # Connect errors carry a SQLSTATE under asyncpg: none of them may reach the agent.
        try:
            connection = await engine.connect()
        except Exception as error:
            raise _unreachable(error) from None
        try:
            await connection.execution_options(
                isolation_level="REPEATABLE READ", postgresql_readonly=True
            )
            transaction = await connection.begin()
            try:
                await connection.execute(text(f"SET LOCAL statement_timeout = {int(timeout_ms)}"))
                if (scope_token := SCOPE_TOKEN.get()) is not None:
                    await connection.execute(
                        text("SELECT set_config('app.copilot_token', :t, true)"), {"t": scope_token}
                    )
                # Sent verbatim (':' and '%' are not parameters) as one prepared statement, which
                # PostgreSQL refuses to run if it holds several commands.
                result = await connection.exec_driver_sql(sql)
                columns = list(result.keys())
                rows = [local_row(row) for row in result.fetchmany(max_rows + 1)]
            finally:
                await transaction.rollback()
        finally:
            await connection.close()
    except DBAPIError as error:
        sqlstate = getattr(error.orig, "sqlstate", None) or ""
        if sqlstate == QUERY_CANCELED:
            raise ToolError(
                f"Truy vấn vượt quá {timeout_seconds} giây. Hãy thu hẹp khoảng thời gian, thêm "
                "bộ lọc hoặc gộp bớt."
            ) from None
        if (
            error.connection_invalidated
            or not sqlstate
            or sqlstate.startswith(CONNECTION_ERROR_CLASS)
        ):
            raise _unreachable(error.orig) from None
        raise ToolError(f"Database báo lỗi {sqlstate}: {_database_message(error)}") from None
    except (SQLAlchemyError, OSError, TimeoutError) as error:
        raise _unreachable(error) from None
    finally:
        await engine.dispose()
    return QueryRows(
        columns=columns,
        rows=rows[:max_rows],
        truncated=len(rows) > max_rows,
        elapsed_ms=int((time.monotonic() - started) * 1000),
    )
