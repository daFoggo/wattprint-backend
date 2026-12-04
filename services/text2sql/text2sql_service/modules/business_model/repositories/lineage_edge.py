from collections.abc import Collection
from uuid import UUID

from sqlalchemy import select
from wattprint_common.base_repository import BaseRepository

from ..models import LineageEdge


class LineageEdgeRepository(BaseRepository[LineageEdge]):
    model = LineageEdge

    async def read_between(self, dictionary_ids: Collection[UUID]) -> list[LineageEdge]:
        if not dictionary_ids:
            return []
        statement = select(self.model).where(
            self.model.source_table_dictionary_id.in_(dictionary_ids),
            self.model.target_table_dictionary_id.in_(dictionary_ids),
        )
        return list((await self.session.scalars(statement)).all())

    async def read_by_key(self, source_id: UUID, target_id: UUID, kind: str) -> LineageEdge | None:
        return await self.session.scalar(
            select(self.model).where(
                self.model.source_table_dictionary_id == source_id,
                self.model.target_table_dictionary_id == target_id,
                self.model.kind == kind,
            )
        )
