from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from cryptography.fernet import Fernet
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError, IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from text2sql_service.database import async_url
from text2sql_service.settings import settings

from ..models import DatabaseConnection
from ..repositories import DatabaseConnectionRepository
from ..utils.exceptions import (
    ConnectionAlreadyExistsError,
    ConnectionNotFoundError,
    InvalidConnectionError,
    SourceDatabaseUnavailableError,
)
from .metadata_scope import SCOPE_FIELDS, MetadataScope, checked_patterns


@dataclass(frozen=True)
class ConnectionSummary:
    id: UUID
    name: str
    dialect: str
    driver: str | None
    is_active: bool
    schema_includes: list[str]
    schema_excludes: list[str]
    table_includes: list[str]
    table_excludes: list[str]
    created_at: datetime
    updated_at: datetime


async def probe_source_database(url: URL) -> None:
    engine = create_async_engine(async_url(url), poolclass=NullPool, connect_args={"timeout": 5})
    try:
        async with engine.connect():
            pass
    finally:
        await engine.dispose()


class ConnectionService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        encryption_key: str | None = None,
        probe: Callable[[URL], None] = probe_source_database,
    ) -> None:
        key = (
            encryption_key
            if encryption_key is not None
            else settings.require_connection_encryption_key()
        )
        self.cipher = Fernet(key.encode())
        self.session = session
        self.repository = DatabaseConnectionRepository(session)
        self.probe = probe

    async def test_connection(self, uri: str) -> tuple[str, str]:
        url = self._parse_url(uri)
        await self._probe(url)
        return "postgresql", "psycopg"

    async def register(
        self,
        *,
        name: str,
        uri: str,
        schema_includes: list[str] | None = None,
        schema_excludes: list[str] | None = None,
        table_includes: list[str] | None = None,
        table_excludes: list[str] | None = None,
    ) -> ConnectionSummary:
        clean_name = name.strip()
        if not clean_name or len(clean_name) > 255:
            raise InvalidConnectionError()
        if await self.repository.read_by_name(clean_name) is not None:
            raise ConnectionAlreadyExistsError()

        url = self._parse_url(uri)
        await self._probe(url)
        ciphertext = self.cipher.encrypt(uri.encode("utf-8")).decode("ascii")
        entity = DatabaseConnection(
            name=clean_name,
            dialect="postgresql",
            driver="psycopg",
            uri_ciphertext=ciphertext,
            is_active=True,
            schema_includes=checked_patterns(
                schema_includes if schema_includes is not None else []
            ),
            schema_excludes=checked_patterns(
                schema_excludes if schema_excludes is not None else []
            ),
            table_includes=checked_patterns(table_includes if table_includes is not None else []),
            table_excludes=checked_patterns(table_excludes if table_excludes is not None else []),
        )
        try:
            self.session.add(entity)
            await self.session.flush()
        except IntegrityError:
            raise ConnectionAlreadyExistsError() from None
        return self._summary(entity)

    async def list_connections(
        self, *, offset: int = 0, limit: int = 100
    ) -> list[ConnectionSummary]:
        return [
            self._summary(entity)
            for entity in await self.repository.read_many(
                order_by=[DatabaseConnection.id], offset=offset, limit=limit
            )
        ]

    async def get_connection(self, connection_id: UUID) -> ConnectionSummary:
        entity = await self.repository.read_by_id(connection_id)
        if entity is None:
            raise ConnectionNotFoundError()
        return self._summary(entity)

    async def update(self, connection_id: UUID, changes: dict[str, Any]) -> ConnectionSummary:
        entity = await self.repository.read_by_id(connection_id)
        if entity is None:
            raise ConnectionNotFoundError()
        values: dict[str, Any] = {}
        if "name" in changes:
            name = changes["name"]
            if not isinstance(name, str) or not name.strip() or len(name.strip()) > 255:
                raise InvalidConnectionError()
            clean_name = name.strip()
            existing = await self.repository.read_by_name(clean_name)
            if existing is not None and existing.id != connection_id:
                raise ConnectionAlreadyExistsError()
            values["name"] = clean_name
        if "is_active" in changes:
            active = changes["is_active"]
            if not isinstance(active, bool):
                raise InvalidConnectionError()
            values["is_active"] = active
        if "uri" in changes:
            uri = changes["uri"]
            if not isinstance(uri, str):
                raise InvalidConnectionError()
            url = self._parse_url(uri)
            await self._probe(url)
            values["uri_ciphertext"] = self.cipher.encrypt(uri.encode("utf-8")).decode("ascii")
            values["dialect"] = "postgresql"
            values["driver"] = "psycopg"
        for field in SCOPE_FIELDS:
            if field in changes:
                values[field] = checked_patterns(changes[field])
        if not values:
            raise InvalidConnectionError()
        try:
            await self.repository.update(entity, **values)
        except IntegrityError:
            raise ConnectionAlreadyExistsError() from None
        return self._summary(entity)

    async def delete(self, connection_id: UUID) -> None:
        if not await self.repository.delete_by_id(connection_id):
            raise ConnectionNotFoundError()

    def _parse_url(self, uri: str) -> URL:
        if not uri or not uri.strip():
            raise InvalidConnectionError()
        try:
            url = make_url(uri)
        except ArgumentError, ValueError, TypeError:
            raise InvalidConnectionError() from None
        if url.drivername != "postgresql+psycopg" or not url.host or not url.database:
            raise InvalidConnectionError()
        try:
            port = url.port
        except ValueError:
            raise InvalidConnectionError() from None
        if port is not None and not 1 <= port <= 65535:
            raise InvalidConnectionError()
        return url

    async def _probe(self, url: URL) -> None:
        try:
            await self.probe(url)
        except SQLAlchemyError, OSError, TimeoutError, TypeError, ValueError:
            raise SourceDatabaseUnavailableError() from None

    @staticmethod
    def _summary(entity: DatabaseConnection) -> ConnectionSummary:
        scope = MetadataScope(entity)
        return ConnectionSummary(
            id=entity.id,
            name=entity.name,
            dialect=entity.dialect,
            driver=entity.driver,
            is_active=entity.is_active,
            schema_includes=scope.schema_includes,
            schema_excludes=scope.schema_excludes,
            table_includes=scope.table_includes,
            table_excludes=scope.table_excludes,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
