# The notification service's own database: hand-written revisions, no --autogenerate.
import asyncio

from sqlalchemy.ext.asyncio import create_async_engine
from wattprint_common.db_roles import grant_runtime_role, migrate_url

from alembic import context
from notification_service import models  # noqa: F401
from notification_service.database import Base
from notification_service.settings import settings

target_metadata = Base.metadata


def _run(connection):
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
        grant_runtime_role(connection, "NOTIFICATION", "notification_app")


async def _run_online():
    engine = create_async_engine(migrate_url("NOTIFICATION", settings.notification_database_url))
    async with engine.connect() as conn:
        await conn.run_sync(_run)
    await engine.dispose()


if context.is_offline_mode():
    context.configure(
        url=settings.notification_database_url, target_metadata=target_metadata, literal_binds=True
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    asyncio.run(_run_online())
