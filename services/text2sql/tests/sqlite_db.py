"""One SQLite file behind a sync engine (seeding, assertions) and the async one the app uses."""

import sqlite3
import tempfile
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from text2sql_service.base_model import TECHNICAL_SCHEMA, Base


@event.listens_for(Engine, "connect")
def attach_technical_schema_to_sqlite(dbapi_connection: object, connection_record: object) -> None:
    if isinstance(dbapi_connection, sqlite3.Connection):
        attached = {row[1] for row in dbapi_connection.execute("PRAGMA database_list")}
        if TECHNICAL_SCHEMA not in attached:
            dbapi_connection.execute(f"ATTACH DATABASE ':memory:' AS {TECHNICAL_SCHEMA}")


class SqliteDatabase:
    def __init__(self) -> None:
        self.folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        main = (Path(self.folder.name) / "main.db").as_posix()
        self.technical = (Path(self.folder.name) / "technical.db").as_posix()
        self.engine = create_engine(f"sqlite:///{main}")
        # NullPool: each TestClient request runs on its own event loop.
        self.async_engine = create_async_engine(f"sqlite+aiosqlite:///{main}", poolclass=NullPool)
        for engine in (self.engine, self.async_engine.sync_engine):
            event.listen(engine, "connect", self._prepare)
        self.sessions = async_sessionmaker(self.async_engine, expire_on_commit=False)
        # The metadata is shared with every service imported in this process.
        tables = [
            table
            for table in Base.metadata.tables.values()
            if table.schema in (None, TECHNICAL_SCHEMA)
        ]
        Base.metadata.create_all(self.engine, tables=tables)

    def _prepare(self, dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA database_list")
        # The hook above attaches an in-memory `technical` to plain sqlite3 connections.
        if any(row[1] == TECHNICAL_SCHEMA for row in cursor.fetchall()):
            cursor.execute(f"DETACH DATABASE {TECHNICAL_SCHEMA}")
        cursor.execute(f"ATTACH DATABASE '{self.technical}' AS {TECHNICAL_SCHEMA}")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    def dispose(self) -> None:
        self.engine.dispose()
        self.folder.cleanup()
