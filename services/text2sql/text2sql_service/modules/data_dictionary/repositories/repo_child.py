from collections.abc import Iterable
from typing import ClassVar, TypeVar
from uuid import UUID

from sqlalchemy import delete, select
from wattprint_common.base_repository import BaseRepository

from text2sql_service.base_model import BaseModel

ChildModel = TypeVar("ChildModel", bound=BaseModel)


class ChildRepository(BaseRepository[ChildModel]):
    parent_key: ClassVar[str]

    async def read_by_parent_ids(self, parent_ids: Iterable[UUID]) -> list[ChildModel]:
        ids = list(parent_ids)
        if not ids:
            return []
        statement = (
            select(self.model)
            .where(getattr(self.model, self.parent_key).in_(ids))
            .order_by(self.model.id)
        )
        return list((await self.session.scalars(statement)).all())

    async def delete_by_parent_id(self, parent_id: UUID) -> None:
        statement = delete(self.model).where(getattr(self.model, self.parent_key) == parent_id)
        await self.session.execute(statement, execution_options={"synchronize_session": False})
