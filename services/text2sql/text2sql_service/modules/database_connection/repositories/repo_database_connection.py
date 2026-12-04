from sqlalchemy import select
from wattprint_common.base_repository import BaseRepository

from ..models import DatabaseConnection


class DatabaseConnectionRepository(BaseRepository[DatabaseConnection]):
    model = DatabaseConnection

    async def read_by_name(self, name: str) -> DatabaseConnection | None:
        return await self.session.scalar(select(self.model).where(self.model.name == name))
