from collections.abc import Collection
from uuid import UUID

from sqlalchemy import delete, select
from wattprint_common.base_repository import BaseRepository

from ..models import DatabaseSchema
from .repo_by_ids import ReadByIds


class DatabaseSchemaRepository(ReadByIds, BaseRepository[DatabaseSchema]):
    model = DatabaseSchema

    async def read_by_connection_id(self, connection_id: UUID) -> list[DatabaseSchema]:
        statement = (
            select(self.model)
            .where(self.model.connection_id == connection_id)
            .order_by(self.model.name)
        )
        return list((await self.session.scalars(statement)).all())

    async def read_by_connection_and_name(
        self, connection_id: UUID, name: str
    ) -> DatabaseSchema | None:
        statement = select(self.model).where(
            self.model.connection_id == connection_id, self.model.name == name
        )
        return await self.session.scalar(statement)

    async def delete_missing(self, connection_id: UUID, names: Collection[str]) -> None:
        statement = delete(self.model).where(
            self.model.connection_id == connection_id, self.model.name.not_in(names)
        )
        await self.session.execute(statement, execution_options={"synchronize_session": False})
