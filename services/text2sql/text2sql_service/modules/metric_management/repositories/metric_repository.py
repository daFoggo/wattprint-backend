from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.modules.database_connection.api import (
    DatabaseSchema,
    DatabaseTable,
)

from ..models import Metric


class MetricRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, metric_id: UUID) -> Metric | None:
        return await self.session.get(Metric, metric_id)

    async def list(self, connection_id: UUID | None = None) -> list[Metric]:
        statement = select(Metric).order_by(Metric.name, Metric.id)
        if connection_id is not None:
            table_ids = (
                select(DatabaseTable.id)
                .join(DatabaseSchema)
                .where(DatabaseSchema.connection_id == connection_id)
            )
            statement = statement.where(Metric.table_id.in_(table_ids))
        return list(await self.session.scalars(statement))

    async def find_by_name(self, table_id: UUID, name: str) -> Metric | None:
        return await self.session.scalar(
            select(Metric).where(
                Metric.table_id == table_id,
                Metric.name == name,
            )
        )
