"""Alembic migration environment for the application metadata database."""

import asyncio

from sqlalchemy import pool
from sqlalchemy.ext.asyncio import create_async_engine
from wattprint_common.db_roles import grant_runtime_role, migrate_url

from alembic import context
from text2sql_service.base_model import TECHNICAL_SCHEMA, Base
from text2sql_service.database import async_url
from text2sql_service.model_registry import register_all_models
from text2sql_service.settings import Settings

register_all_models()
target_metadata = Base.metadata


def include_name(name: str | None, type_: str, parent_names: dict[str, str | None]) -> bool:
    if type_ == "schema":
        return name in (None, TECHNICAL_SCHEMA)
    return True


def database_url() -> str:
    return Settings().require_database_url()


def run_migrations_offline() -> None:
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        include_schemas=True,
        include_name=include_name,
    )
    with context.begin_transaction():
        context.run_migrations()


def _run(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        include_schemas=True,
        include_name=include_name,
    )
    with context.begin_transaction():
        context.run_migrations()
        grant_runtime_role(connection, "TEXT2SQL", "text2sql_app")


async def run_migrations_online() -> None:
    url = async_url(migrate_url("TEXT2SQL", database_url()))
    engine = create_async_engine(url, poolclass=pool.NullPool)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(_run)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
