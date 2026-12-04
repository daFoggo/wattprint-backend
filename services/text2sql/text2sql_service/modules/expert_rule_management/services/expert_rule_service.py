import hashlib
import json
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from text2sql_service.base_model import utcnow
from text2sql_service.modules.business_model.api import (
    DomainAssignment,
)
from text2sql_service.modules.database_connection.api import (
    DatabaseColumn,
    DatabaseConnection,
    DatabaseSchema,
    DatabaseTable,
)
from text2sql_service.modules.glossary_management.api import (
    GlossaryService,
    GlossaryTerm,
)
from text2sql_service.modules.metric_management.api import (
    Metric,
)

from ..models import (
    ExpertRule,
    ExpertRuleGlossaryLink,
    ExpertRuleMetricLink,
    ExpertRuleRevision,
    expert_rule_domains,
)
from ..repositories import ExpertRuleRepository
from ..utils.exceptions import (
    ExpertRuleConflictError,
    ExpertRuleNotFoundError,
    ExpertRuleValidationError,
)


class ExpertRuleService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = ExpertRuleRepository(session)
        self.glossary = GlossaryService(session)
        self.domains = DomainAssignment(session, expert_rule_domains, "rule_id")

    async def list_rules(self, connection_id: UUID) -> list[dict[str, Any]]:
        await self._connection(connection_id)
        return [await self._serialize(rule) for rule in await self.repository.list(connection_id)]

    async def get_rule(self, rule_id: UUID) -> dict[str, Any]:
        return await self._serialize(await self._rule(rule_id))

    async def list_revisions(self, rule_id: UUID) -> list[dict[str, Any]]:
        rule = await self._rule(rule_id)
        return [
            await self._revision(revision) for revision in await self.repository.revisions(rule.id)
        ]

    async def create_rule(self, values: dict[str, Any]) -> dict[str, Any]:
        connection_id = values["connection_id"]
        table_id = values["table_id"]
        await self._connection(connection_id)
        await self._table(connection_id, table_id)
        name = " ".join(values["name"].split())
        if not name or await self.repository.find_name(connection_id, name.casefold()):
            raise ExpertRuleConflictError("Tên expert rule đã tồn tại trong kết nối này.")
        content = await self._content(values, connection_id, table_id)
        domain_ids = await self._domain_ids(values.get("business_domain_ids") or [])
        rule = ExpertRule(
            connection_id=connection_id,
            table_id=table_id,
            name=name,
            normalized_name=name.casefold(),
        )
        self.session.add(rule)
        await self.session.flush()
        await self.domains.replace(rule.id, domain_ids)
        await self._add_revision(rule.id, 1, content)
        return await self._serialize(rule)

    async def update_rule(self, rule_id: UUID, values: dict[str, Any]) -> dict[str, Any]:
        rule = await self._rule(rule_id, lock=True)
        current = (await self.repository.revisions(rule.id))[0]
        self._expected(current, values["expected_revision"])
        content = await self._content(values, rule.connection_id, rule.table_id)
        domain_ids = await self._domain_ids(values.get("business_domain_ids") or [])
        same = (
            current.description == content["description"]
            and current.conditions == content["conditions"]
            and current.exceptions == content["exceptions"]
            and current.examples == content["examples"]
            and await self._glossary_targets(current.id) == content["glossary"]
            and await self._metric_targets(current.id) == content["metrics"]
        )
        if same and current.status != "revoked":
            if await self.domains.ids(rule.id) != set(domain_ids):
                await self.domains.replace(rule.id, domain_ids)
                rule.updated_at = utcnow()
                await self.session.flush()
            return await self._serialize(rule)
        await self.domains.replace(rule.id, domain_ids)
        rule.updated_at = utcnow()
        await self._add_revision(rule.id, current.number + 1, content)
        return await self._serialize(rule)

    async def approve(self, rule_id: UUID, expected_revision: int) -> dict[str, Any]:
        rule = await self._rule(rule_id, lock=True)
        current = (await self.repository.revisions(rule.id))[0]
        self._expected(current, expected_revision)
        if current.status != "draft":
            raise ExpertRuleConflictError("Chỉ có thể duyệt bản nháp hiện tại.")
        if not await self._revision_is_live(rule, current):
            raise ExpertRuleConflictError(
                "Liên kết hoặc điều kiện đã thay đổi; hãy sửa bản nháp trước khi duyệt."
            )
        current.status = "approved"
        rule.updated_at = utcnow()
        await self.session.flush()
        return await self._serialize(rule)

    async def revoke(self, rule_id: UUID, expected_revision: int) -> dict[str, Any]:
        rule = await self._rule(rule_id, lock=True)
        revisions = await self.repository.revisions(rule.id)
        self._expected(revisions[0], expected_revision)
        serving = self._serving(revisions)
        if serving is None:
            raise ExpertRuleConflictError("Expert rule chưa có bản được duyệt để thu hồi.")
        content = {
            "description": serving.description,
            "conditions": serving.conditions,
            "exceptions": serving.exceptions,
            "examples": serving.examples,
            "glossary": [
                (link.term_id, link.glossary_revision_id)
                for link in await self.repository.glossary_links(serving.id)
            ],
            "metrics": [
                (link.metric_id, link.fingerprint)
                for link in await self.repository.metric_links(serving.id)
            ],
        }
        rule.updated_at = utcnow()
        await self._add_revision(rule.id, revisions[0].number + 1, content, status="revoked")
        return await self._serialize(rule)

    async def delete_rule(self, rule_id: UUID) -> None:
        await self.session.delete(await self._rule(rule_id, lock=True))
        await self.session.flush()

    async def discovery(self, connection_id: UUID) -> list[dict[str, Any]]:
        await self._connection(connection_id)
        result = []
        for rule in await self.repository.list(connection_id):
            serving = self._serving(await self.repository.revisions(rule.id))
            if serving is None or not await self._revision_is_live(rule, serving):
                continue
            result.append(
                {
                    "id": rule.id,
                    "table_id": rule.table_id,
                    "name": rule.name,
                    "business_domains": await self.domains.read_one(rule.id),
                    "description": serving.description,
                    "conditions": serving.conditions,
                    "exceptions": serving.exceptions,
                    "examples": serving.examples,
                    "glossary_term_ids": await self._glossary_ids(serving.id),
                    "metric_ids": await self._metric_ids(serving.id),
                }
            )
        return result

    async def options(self, connection_id: UUID) -> list[dict[str, Any]]:
        await self._connection(connection_id)
        tables = list(
            await self.session.scalars(
                select(DatabaseTable)
                .join(DatabaseSchema)
                .where(DatabaseSchema.connection_id == connection_id)
                .order_by(DatabaseTable.name)
            )
        )
        result = []
        for table in tables:
            columns = list(
                await self.session.scalars(
                    select(DatabaseColumn)
                    .where(DatabaseColumn.table_id == table.id)
                    .order_by(DatabaseColumn.ordinal_position)
                )
            )
            metrics = list(
                await self.session.scalars(
                    select(Metric)
                    .where(Metric.table_id == table.id, Metric.is_active.is_(True))
                    .order_by(Metric.name)
                )
            )
            terms = []
            for term in await self.glossary.repository.list(connection_id):
                serving = await self.glossary.serving_revision(term.id)
                if serving and await self._term_matches_table(connection_id, table.id, serving.id):
                    terms.append({"id": term.id, "name": term.canonical_name})
            result.append(
                {
                    "table_id": table.id,
                    "name": table.name,
                    "columns": [
                        {"id": column.id, "name": column.name, "data_type": column.data_type}
                        for column in columns
                    ],
                    "glossary_terms": terms,
                    "metrics": [{"id": metric.id, "name": metric.name} for metric in metrics],
                }
            )
        return result

    async def _content(
        self, values: dict[str, Any], connection_id: UUID, table_id: UUID
    ) -> dict[str, Any]:
        conditions = [
            item if isinstance(item, dict) else item.model_dump() for item in values["conditions"]
        ]
        for condition in conditions:
            column = await self.session.get(DatabaseColumn, condition["column_id"])
            if column is None or column.table_id != table_id:
                raise ExpertRuleValidationError("Cột điều kiện không thuộc bảng của expert rule.")
            condition["column_id"] = str(condition["column_id"])
        glossary_ids = values["glossary_term_ids"]
        metric_ids = values["metric_ids"]
        if len(set(glossary_ids)) != len(glossary_ids) or len(set(metric_ids)) != len(metric_ids):
            raise ExpertRuleValidationError("Liên kết glossary hoặc metric bị trùng.")
        glossary = []
        for term_id in sorted(glossary_ids):
            term = await self.session.get(GlossaryTerm, term_id)
            if term is None or term.connection_id != connection_id:
                raise ExpertRuleValidationError("Thuật ngữ không thuộc kết nối đang chọn.")
            serving = await self.glossary.serving_revision(term_id)
            if serving is None or not await self._term_matches_table(
                connection_id, table_id, serving.id
            ):
                raise ExpertRuleValidationError(
                    "Thuật ngữ cần bản đã duyệt liên kết tới bảng của rule."
                )
            glossary.append((term_id, serving.id))
        metrics = []
        for metric_id in sorted(metric_ids):
            metric = await self.session.get(Metric, metric_id)
            if metric is None or not metric.is_active or metric.table_id != table_id:
                raise ExpertRuleValidationError("Metric không thuộc bảng hoặc không còn hoạt động.")
            metrics.append((metric_id, self._metric_fingerprint(metric)))
        return {
            "description": values["description"].strip() or None if values["description"] else None,
            "conditions": conditions,
            "exceptions": [
                item if isinstance(item, dict) else item.model_dump()
                for item in values["exceptions"]
            ],
            "examples": [
                item if isinstance(item, dict) else item.model_dump() for item in values["examples"]
            ],
            "glossary": glossary,
            "metrics": metrics,
        }

    async def _add_revision(
        self, rule_id: UUID, number: int, content: dict[str, Any], status: str = "draft"
    ) -> None:
        revision = ExpertRuleRevision(
            rule_id=rule_id,
            number=number,
            description=content["description"],
            conditions=content["conditions"],
            exceptions=content["exceptions"],
            examples=content["examples"],
            status=status,
        )
        self.session.add(revision)
        await self.session.flush()
        for term_id, glossary_revision_id in content["glossary"]:
            self.session.add(
                ExpertRuleGlossaryLink(
                    revision_id=revision.id,
                    term_id=term_id,
                    glossary_revision_id=glossary_revision_id,
                )
            )
        for metric_id, fingerprint in content["metrics"]:
            self.session.add(
                ExpertRuleMetricLink(
                    revision_id=revision.id,
                    metric_id=metric_id,
                    fingerprint=fingerprint,
                )
            )
        await self.session.flush()

    async def _revision_is_live(self, rule: ExpertRule, revision: ExpertRuleRevision) -> bool:
        try:
            await self._table(rule.connection_id, rule.table_id)
            for condition in revision.conditions:
                column = await self.session.get(DatabaseColumn, UUID(condition["column_id"]))
                if column is None or column.table_id != rule.table_id:
                    return False
            glossary_links = await self.repository.glossary_links(revision.id)
            if not glossary_links:
                return False
            for link in glossary_links:
                term = await self.session.get(GlossaryTerm, link.term_id)
                if term is None or term.connection_id != rule.connection_id:
                    return False
                serving = await self.glossary.serving_revision(link.term_id)
                if serving is None or serving.id != link.glossary_revision_id:
                    return False
                if not await self._term_matches_table(
                    rule.connection_id, rule.table_id, serving.id
                ):
                    return False
            for link in await self.repository.metric_links(revision.id):
                metric = await self.session.get(Metric, link.metric_id)
                if metric is None or not metric.is_active or metric.table_id != rule.table_id:
                    return False
                if self._metric_fingerprint(metric) != link.fingerprint:
                    return False
            return True
        except ExpertRuleValidationError, ValueError:
            return False

    async def _term_matches_table(
        self, connection_id: UUID, table_id: UUID, revision_id: UUID
    ) -> bool:
        for link in await self.glossary.live_links(connection_id, revision_id):
            object_id = UUID(link["id"])
            if link["kind"] == "table" and object_id == table_id:
                return True
            if link["kind"] == "column":
                column = await self.session.get(DatabaseColumn, object_id)
                if column is not None and column.table_id == table_id:
                    return True
            if link["kind"] == "metric":
                metric = await self.session.get(Metric, object_id)
                if metric is not None and metric.table_id == table_id:
                    return True
        return False

    @staticmethod
    def _metric_fingerprint(metric: Metric) -> str:
        value = [
            str(metric.table_id),
            metric.name,
            metric.expression,
            metric.description,
            metric.is_active,
        ]
        return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode("utf-8")).hexdigest()

    async def _glossary_ids(self, revision_id: UUID) -> list[UUID]:
        return [link.term_id for link in await self.repository.glossary_links(revision_id)]

    async def _metric_ids(self, revision_id: UUID) -> list[UUID]:
        return [link.metric_id for link in await self.repository.metric_links(revision_id)]

    async def _glossary_targets(self, revision_id: UUID) -> list[tuple[UUID, UUID]]:
        return [
            (link.term_id, link.glossary_revision_id)
            for link in await self.repository.glossary_links(revision_id)
        ]

    async def _metric_targets(self, revision_id: UUID) -> list[tuple[UUID, str]]:
        return [
            (link.metric_id, link.fingerprint)
            for link in await self.repository.metric_links(revision_id)
        ]

    async def _connection(self, connection_id: UUID) -> None:
        if await self.session.get(DatabaseConnection, connection_id) is None:
            raise ExpertRuleValidationError("Kết nối không tồn tại.")

    async def _table(self, connection_id: UUID, table_id: UUID) -> None:
        owner = await self.session.scalar(
            select(DatabaseSchema.connection_id)
            .join(DatabaseTable, DatabaseTable.schema_id == DatabaseSchema.id)
            .where(DatabaseTable.id == table_id)
        )
        if owner != connection_id:
            raise ExpertRuleValidationError("Bảng không thuộc kết nối đang chọn.")

    async def _rule(self, rule_id: UUID, lock: bool = False) -> ExpertRule:
        rule = await self.repository.get(rule_id, lock)
        if rule is None:
            raise ExpertRuleNotFoundError()
        return rule

    async def _domain_ids(self, domain_ids: list[UUID]) -> list[UUID]:
        if await self.domains.unknown(domain_ids):
            raise ExpertRuleValidationError("Miền nghiệp vụ không tồn tại.")
        return list(dict.fromkeys(domain_ids))

    @staticmethod
    def _expected(current: ExpertRuleRevision, expected: int) -> None:
        if current.number != expected:
            raise ExpertRuleConflictError()

    @staticmethod
    def _serving(revisions: list[ExpertRuleRevision]) -> ExpertRuleRevision | None:
        for revision in revisions:
            if revision.status == "revoked":
                return None
            if revision.status == "approved":
                return revision
        return None

    async def _revision(self, revision: ExpertRuleRevision) -> dict[str, Any]:
        return {
            "number": revision.number,
            "status": revision.status,
            "description": revision.description,
            "conditions": revision.conditions,
            "exceptions": revision.exceptions,
            "examples": revision.examples,
            "glossary_term_ids": await self._glossary_ids(revision.id),
            "metric_ids": await self._metric_ids(revision.id),
            "created_at": revision.created_at,
        }

    async def _serialize(self, rule: ExpertRule) -> dict[str, Any]:
        revisions = await self.repository.revisions(rule.id)
        serving = self._serving(revisions)
        return {
            "id": rule.id,
            "connection_id": rule.connection_id,
            "table_id": rule.table_id,
            "name": rule.name,
            "business_domains": await self.domains.read_one(rule.id),
            "current": await self._revision(revisions[0]),
            "serving": await self._revision(serving) if serving else None,
            "is_discoverable": serving is not None and await self._revision_is_live(rule, serving),
            "created_at": rule.created_at,
            "updated_at": rule.updated_at,
        }
