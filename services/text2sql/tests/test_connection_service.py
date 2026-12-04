import unittest
from uuid import uuid7

from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlite_db import SqliteDatabase

from text2sql_service.modules.database_connection.models import DatabaseConnection
from text2sql_service.modules.database_connection.services import ConnectionService
from text2sql_service.modules.database_connection.utils.exceptions import (
    ConnectionAlreadyExistsError,
    ConnectionNotFoundError,
    InvalidConnectionError,
    SourceDatabaseUnavailableError,
)

SOURCE_URI = "postgresql+psycopg://reader:secret@db.example.test:5432/source"


class ConnectionServiceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.database = SqliteDatabase()
        self.session = self.database.sessions()
        self.key = Fernet.generate_key()
        self.probed = []

        async def probe(url):
            self.probed.append(url)

        self.service = ConnectionService(
            self.session, encryption_key=self.key.decode(), probe=probe
        )

    async def asyncTearDown(self) -> None:
        await self.session.rollback()
        await self.session.close()
        self.database.dispose()

    async def test_register_encrypts_uri_and_returns_only_safe_fields(self) -> None:
        summary = await self.service.register(name="  Analytics  ", uri=SOURCE_URI)
        entity = await self.session.scalar(select(DatabaseConnection))

        self.assertEqual(summary.name, "Analytics")
        self.assertEqual(summary.id.version, 7)
        self.assertEqual(summary.dialect, "postgresql")
        self.assertEqual(summary.driver, "psycopg")
        self.assertNotIn("uri", vars(summary))
        self.assertNotIn("secret", entity.uri_ciphertext)
        self.assertEqual(
            Fernet(self.key).decrypt(entity.uri_ciphertext.encode()).decode(), SOURCE_URI
        )
        self.assertEqual(len(self.probed), 1)
        self.assertEqual((await self.service.get_connection(summary.id)).id, summary.id)
        self.assertEqual([item.id for item in await self.service.list_connections()], [summary.id])
        self.assertTrue(self.session.in_transaction())

    async def test_duplicate_name_is_rejected_before_probe(self) -> None:
        await self.service.register(name="Analytics", uri=SOURCE_URI)
        with self.assertRaises(ConnectionAlreadyExistsError):
            await self.service.register(name="Analytics", uri=SOURCE_URI)
        self.assertEqual(len(self.probed), 1)

    async def test_invalid_url_and_name_do_not_create_rows(self) -> None:
        with self.assertRaises(InvalidConnectionError):
            await self.service.register(name=" ", uri=SOURCE_URI)
        with self.assertRaises(InvalidConnectionError):
            await self.service.register(name="Invalid", uri="sqlite:///tmp/example.db")
        self.assertEqual(await self.service.list_connections(), [])

    async def test_probe_failure_uses_safe_error(self) -> None:
        async def unavailable(_url):
            raise OSError("secret connection detail")

        service = ConnectionService(
            self.session, encryption_key=self.key.decode(), probe=unavailable
        )
        with self.assertRaises(SourceDatabaseUnavailableError) as error:
            await service.register(name="Unavailable", uri=SOURCE_URI)
        self.assertNotIn("secret", str(error.exception))
        self.assertEqual(await self.service.list_connections(), [])

    async def test_missing_connection(self) -> None:
        with self.assertRaises(ConnectionNotFoundError):
            await self.service.get_connection(uuid7())


if __name__ == "__main__":
    unittest.main()
