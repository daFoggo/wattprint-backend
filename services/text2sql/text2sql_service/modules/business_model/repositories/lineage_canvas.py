from uuid import UUID

from sqlalchemy import select
from wattprint_common.base_repository import BaseRepository

from ..models import LineageCanvas


class LineageCanvasRepository(BaseRepository[LineageCanvas]):
    model = LineageCanvas

    async def read_by_connection_id(self, connection_id: UUID) -> LineageCanvas | None:
        return await self.session.scalar(
            select(self.model).where(self.model.connection_id == connection_id)
        )
