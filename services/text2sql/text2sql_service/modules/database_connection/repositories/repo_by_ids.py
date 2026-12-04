from collections.abc import Iterable
from uuid import UUID

from sqlalchemy import select


class ReadByIds:
    async def read_by_ids(self, entity_ids: Iterable[UUID]) -> list:
        """Rows in the order asked for; unknown ids are skipped."""
        ordered_ids = list(dict.fromkeys(entity_ids))
        if not ordered_ids:
            return []
        statement = select(self.model).where(self.model.id.in_(ordered_ids))
        rows = {row.id: row for row in await self.session.scalars(statement)}
        return [rows[entity_id] for entity_id in ordered_ids if entity_id in rows]
