from collections.abc import Collection
from uuid import UUID

from sqlalchemy import delete, select
from wattprint_common.base_repository import BaseRepository

from ..models import DatabaseTable
from .repo_by_ids import ReadByIds


class DatabaseTableRepository(ReadByIds, BaseRepository[DatabaseTable]):
    model = DatabaseTable

    async def read_by_schema_id(self, schema_id: UUID) -> list[DatabaseTable]:
        statement = (
            select(self.model).where(self.model.schema_id == schema_id).order_by(self.model.name)
        )
        return list((await self.session.scalars(statement)).all())

    async def read_by_schema_ids(self, schema_ids: Collection[UUID]) -> list[DatabaseTable]:
        if not schema_ids:
            return []
        statement = (
            select(self.model).where(self.model.schema_id.in_(schema_ids)).order_by(self.model.name)
        )
        return list((await self.session.scalars(statement)).all())

    async def read_by_schema_and_name(self, schema_id: UUID, name: str) -> DatabaseTable | None:
        statement = select(self.model).where(
            self.model.schema_id == schema_id, self.model.name == name
        )
        return await self.session.scalar(statement)

    async def delete_missing(self, schema_id: UUID, names: Collection[str]) -> None:
        statement = delete(self.model).where(
            self.model.schema_id == schema_id, self.model.name.not_in(names)
        )
        await self.session.execute(statement, execution_options={"synchronize_session": False})
