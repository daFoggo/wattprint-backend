from sqlalchemy import select
from wattprint_common.base_repository import BaseRepository

from ..models import DatabaseConnection


class DatabaseConnectionRepository(BaseRepository[DatabaseConnection]):
    model = DatabaseConnection

    async def read_by_name(self, name: str) -> DatabaseConnection | None:
        return await self.session.scalar(select(self.model).where(self.model.name == name))

    async def read_active(self) -> list[DatabaseConnection]:
        statement = (
            select(self.model).where(self.model.is_active.is_(True)).order_by(self.model.name)
        )
        return list((await self.session.scalars(statement)).all())
