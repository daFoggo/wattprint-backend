from uuid import UUID

from sqlalchemy import select
from wattprint_common.base_repository import BaseRepository

from ..models import BusinessCanvas


class BusinessCanvasRepository(BaseRepository[BusinessCanvas]):
    model = BusinessCanvas

    async def read_by_connection_id(self, connection_id: UUID) -> BusinessCanvas | None:
        return await self.session.scalar(
            select(self.model).where(self.model.connection_id == connection_id)
        )
