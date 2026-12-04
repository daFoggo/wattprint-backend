from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from text2sql_service.common.base_model import utc_now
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
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = MetricRepository(session)
        self.domains = DomainAssignment(session, metric_domains, "metric_id")

    def list_metrics(self, connection_id: UUID | None = None) -> list[dict[str, Any]]:
        rows = self.repository.list(connection_id)
        domains = self.domains.read([row.id for row in rows])
        return [self._metric(row, domains.get(row.id, [])) for row in rows]

    def get_metric(self, metric_id: UUID) -> dict[str, Any]:
        row = self.repository.get(metric_id)
        if row is None:
            raise MetricNotFoundError()
        return self._metric(row, self.domains.read_one(row.id))

    def create_metric(self, values: dict[str, Any]) -> dict[str, Any]:
        table_id = values["table_id"]
        self._require_table(table_id)
        name = values["name"].strip()
        expression = values["expression"].strip()
        self._validate(name, expression)
        if self.repository.find_by_name(table_id, name):
            raise MetricAlreadyExistsError()
        domain_ids = self._domain_ids(values.get("business_domain_ids") or [])
        row = Metric(table_id=table_id, name=name, expression=expression)
        self._apply_editable(row, values)
        self.session.add(row)
        self.session.flush()
        self.domains.replace(row.id, domain_ids)
        return self._metric(row, self.domains.read_one(row.id))

    def update_metric(self, metric_id: UUID, values: dict[str, Any]) -> dict[str, Any]:
        row = self.repository.get(metric_id)
        if row is None:
            raise MetricNotFoundError()
        domain_ids = values.get("business_domain_ids")
        if domain_ids is not None:
            domain_ids = self._domain_ids(domain_ids)
        table_id = values.get("table_id", row.table_id)
        self._require_table(table_id)
        name_value = values.get("name", row.name)
        expression_value = values.get("expression", row.expression)
        if not isinstance(name_value, str) or not isinstance(expression_value, str):
            raise InvalidMetricError()
        name = name_value.strip()
        expression = expression_value.strip()
        self._validate(name, expression)
        existing = self.repository.find_by_name(table_id, name)
        if existing is not None and existing.id != row.id:
            raise MetricAlreadyExistsError()
        row.table_id = table_id
        row.name = name
        row.expression = expression
        self._apply_editable(row, values)
        self._replace_domains(row, domain_ids)
        self.session.flush()
        return self._metric(row, self.domains.read_one(row.id))

    def delete_metric(self, metric_id: UUID) -> None:
        row = self.repository.get(metric_id)
        if row is None:
            raise MetricNotFoundError()
        self.session.delete(row)
        self.session.flush()

    def _require_table(self, table_id: UUID | None) -> None:
        if table_id is None or self.session.get(DatabaseTable, table_id) is None:
            raise InvalidMetricError("Bảng của metric không tồn tại trong metadata standalone.")

    def _domain_ids(self, domain_ids: list[UUID]) -> list[UUID]:
        if self.domains.unknown(domain_ids):
            raise InvalidMetricError("Miền nghiệp vụ không tồn tại.")
        return list(dict.fromkeys(domain_ids))

    def _replace_domains(self, row: Metric, domain_ids: list[UUID] | None) -> None:
        if domain_ids is None or self.domains.ids(row.id) == set(domain_ids):
            return
        self.domains.replace(row.id, domain_ids)
        # The join table is not an ORM entity; touching the row lets the ingestion trigger see the
        # change.
        row.updated_at = utc_now()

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
