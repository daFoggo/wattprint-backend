import asyncio

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine
from wattprint_common.db_roles import migrate_url

from text2sql_service.database import async_url, get_async_engine, get_async_session_factory
from text2sql_service.model_registry import register_all_models
from text2sql_service.modules.database_connection.api import (
    ConnectionService,
    DatabaseConnectionRepository,
    MetadataService,
)
from text2sql_service.modules.text2sql.api import TOPICS, IngestionJobRepository
from text2sql_service.settings import settings

NAME = "wattprint"
ROLE = "analytics_ro"


# Đặt mật khẩu role đọc, trỏ connection "wattprint" (giữ nguyên id nếu đã có) vào bản đọc và đồng bộ
# metadata.
async def setup() -> None:
    register_all_models()
    if not settings.analytics_ro_password:
        raise SystemExit("Đặt ANALYTICS_RO_PASSWORD trước.")
    password = settings.analytics_ro_password.get_secret_value()
    # A stored source URI always says psycopg (connection_service accepts nothing else).
    url = make_url(settings.require_database_url()).set(
        drivername="postgresql+psycopg", username=ROLE, password=password
    )
    uri = url.render_as_string(hide_password=False)
    # Altering a role takes the owner; the service's own role (text2sql_app) only writes rows.
    owner = create_async_engine(async_url(migrate_url("TEXT2SQL", settings.require_database_url())))
    async with owner.begin() as connection:
        formatted = await connection.execute(
            text(f"SELECT format('ALTER ROLE {ROLE} PASSWORD %L', CAST(:p AS text))"),
            {"p": password},
        )
        await connection.exec_driver_sql(formatted.scalar_one())
        await connection.execute(text(f"ALTER ROLE {ROLE} SET statement_timeout = '15s'"))
    await owner.dispose()
    async with get_async_session_factory()() as session:
        service = ConnectionService(session)
        existing = await DatabaseConnectionRepository(session).read_by_name(NAME)
        if existing is None:
            summary = await service.register(name=NAME, uri=uri, schema_includes=["copilot_ro"])
        else:
            summary = await service.update(
                existing.id, {"uri": uri, "schema_includes": ["copilot_ro"]}
            )
        await session.commit()
        result = await MetadataService(session).sync(summary.id)
        # The worker would only index a new connection at its next scheduled round.
        await IngestionJobRepository(session).enqueue([summary.id], TOPICS)
        await session.commit()
    print(
        f"TEXT2SQL_CONNECTION_ID={summary.id} ({result.table_count} bảng, {result.column_count} "
        "cột)"
    )
    await get_async_engine().dispose()


def main() -> None:
    asyncio.run(setup())


if __name__ == "__main__":
    main()
