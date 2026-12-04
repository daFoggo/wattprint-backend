from sqlalchemy import func, select
from wattprint_common.base_repository import BaseRepository

from ..models import DataLayer


class DataLayerRepository(BaseRepository[DataLayer]):
    model = DataLayer

    async def read_ordered(self) -> list[DataLayer]:
        statement = select(self.model).order_by(
            self.model.level, self.model.sort_order, self.model.name
        )
        return list((await self.session.scalars(statement)).all())

    async def read_by_name(self, name: str) -> DataLayer | None:
        return await self.session.scalar(
            select(self.model).where(func.lower(self.model.name) == name.lower())
        )
