from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.base_model import utcnow
from text2sql_service.modules.business_model.api import (
    DomainAssignment,
)
from text2sql_service.modules.database_connection.api import (
    DatabaseTable,
)

from ..models import Metric, metric_domains
from ..repositories import MetricRepository
from ..utils.exceptions import (
    InvalidMetricError,
    MetricAlreadyExistsError,
    MetricNotFoundError,
)


class MetricService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = MetricRepository(session)
        self.domains = DomainAssignment(session, metric_domains, "metric_id")

    async def list_metrics(self, connection_id: UUID | None = None) -> list[dict[str, Any]]:
        rows = await self.repository.list(connection_id)
        domains = await self.domains.read([row.id for row in rows])
        return [self._metric(row, domains.get(row.id, [])) for row in rows]

    async def get_metric(self, metric_id: UUID) -> dict[str, Any]:
        row = await self.repository.get(metric_id)
        if row is None:
            raise MetricNotFoundError()
        return self._metric(row, await self.domains.read_one(row.id))

    async def create_metric(self, values: dict[str, Any]) -> dict[str, Any]:
        table_id = values["table_id"]
        await self._require_table(table_id)
        name = values["name"].strip()
        expression = values["expression"].strip()
        self._validate(name, expression)
        if await self.repository.find_by_name(table_id, name):
            raise MetricAlreadyExistsError()
        domain_ids = await self._domain_ids(values.get("business_domain_ids") or [])
        row = Metric(table_id=table_id, name=name, expression=expression)
        self._apply_editable(row, values)
        self.session.add(row)
        await self.session.flush()
        await self.domains.replace(row.id, domain_ids)
        return self._metric(row, await self.domains.read_one(row.id))

    async def update_metric(self, metric_id: UUID, values: dict[str, Any]) -> dict[str, Any]:
        row = await self.repository.get(metric_id)
        if row is None:
            raise MetricNotFoundError()
        domain_ids = values.get("business_domain_ids")
        if domain_ids is not None:
            domain_ids = await self._domain_ids(domain_ids)
        table_id = values.get("table_id", row.table_id)
        await self._require_table(table_id)
        name_value = values.get("name", row.name)
        expression_value = values.get("expression", row.expression)
        if not isinstance(name_value, str) or not isinstance(expression_value, str):
            raise InvalidMetricError()
        name = name_value.strip()
        expression = expression_value.strip()
        self._validate(name, expression)
        existing = await self.repository.find_by_name(table_id, name)
        if existing is not None and existing.id != row.id:
            raise MetricAlreadyExistsError()
        row.table_id = table_id
        row.name = name
        row.expression = expression
        self._apply_editable(row, values)
        await self._replace_domains(row, domain_ids)
        await self.session.flush()
        return self._metric(row, await self.domains.read_one(row.id))

    async def delete_metric(self, metric_id: UUID) -> None:
        row = await self.repository.get(metric_id)
        if row is None:
            raise MetricNotFoundError()
        await self.session.delete(row)
        await self.session.flush()

    async def _require_table(self, table_id: UUID | None) -> None:
        if table_id is None or await self.session.get(DatabaseTable, table_id) is None:
            raise InvalidMetricError("Bảng của metric không tồn tại trong metadata standalone.")

    async def _domain_ids(self, domain_ids: list[UUID]) -> list[UUID]:
        if await self.domains.unknown(domain_ids):
            raise InvalidMetricError("Miền nghiệp vụ không tồn tại.")
        return list(dict.fromkeys(domain_ids))

    async def _replace_domains(self, row: Metric, domain_ids: list[UUID] | None) -> None:
        if domain_ids is None or await self.domains.ids(row.id) == set(domain_ids):
            return
        await self.domains.replace(row.id, domain_ids)
        # The join table is not an ORM entity; touching the row lets the ingestion trigger see the
        # change.
        row.updated_at = utcnow()

    @staticmethod
    def _validate(name: str, expression: str) -> None:
        if (
            not name
            or len(name) > 255
            or not expression
            or len(expression) > 10000
            or ";" in expression
        ):
            raise InvalidMetricError("Tên hoặc biểu thức metric không hợp lệ.")

    @staticmethod
    def _apply_editable(row: Metric, values: dict[str, Any]) -> None:
        for field in (
            "label",
            "description",
            "format",
            "currency",
            "metric_type",
            "warning_text",
        ):
            if field in values:
                setattr(row, field, values[field])

    @staticmethod
    def _metric(row: Metric, domains: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            key: getattr(row, key)
            for key in (
                "id",
                "name",
                "label",
                "expression",
                "description",
                "format",
                "currency",
                "metric_type",
                "warning_text",
                "is_active",
                "table_id",
            )
        } | {
            "business_domains": domains,
            "created_at": row.created_at,
            "updated_at": row.updated_at,
        }
