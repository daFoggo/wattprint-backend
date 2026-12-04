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
from text2sql_service.modules.metric_management.api import (
    Metric,
)

from ..models import GlossaryLink, GlossaryRevision, GlossaryTerm, glossary_term_domains
from ..repositories import GlossaryRepository
from ..utils.exceptions import GlossaryConflictError, GlossaryNotFoundError, GlossaryValidationError


class GlossaryService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = GlossaryRepository(session)
        self.domains = DomainAssignment(session, glossary_term_domains, "term_id")

    async def list_terms(self, connection_id: UUID) -> list[dict[str, Any]]:
        await self._connection(connection_id)
        return [await self._serialize(term) for term in await self.repository.list(connection_id)]

    async def get_term(self, term_id: UUID) -> dict[str, Any]:
        return await self._serialize(await self._term(term_id))

    async def list_revisions(self, term_id: UUID) -> list[dict[str, Any]]:
        term = await self._term(term_id)
        return [
            await self._revision(revision) for revision in await self.repository.revisions(term.id)
        ]

    async def serving_revision(self, term_id: UUID) -> GlossaryRevision | None:
        await self._term(term_id)
        return self._serving(await self.repository.revisions(term_id))

    async def live_links(self, connection_id: UUID, revision_id: UUID) -> list[dict[str, str]]:
        return await self._live_links(connection_id, revision_id)

    async def create_term(self, values: dict[str, Any]) -> dict[str, Any]:
        connection_id = values["connection_id"]
        await self._connection(connection_id)
        name = " ".join(values["canonical_name"].split())
        if not name or await self.repository.find_name(connection_id, name.casefold()):
            raise GlossaryConflictError("Tên thuật ngữ đã tồn tại trong kết nối này.")
        content = await self._content(values, connection_id, name)
        domain_ids = await self._domain_ids(values.get("business_domain_ids") or [])
        term = GlossaryTerm(
            connection_id=connection_id, canonical_name=name, normalized_name=name.casefold()
        )
        self.session.add(term)
        await self.session.flush()
        await self.domains.replace(term.id, domain_ids)
        await self._add_revision(term.id, 1, content)
        return await self._serialize(term)

    async def update_term(self, term_id: UUID, values: dict[str, Any]) -> dict[str, Any]:
        term = await self._term(term_id, lock=True)
        revisions = await self.repository.revisions(term.id)
        self._expected(revisions[0], values["expected_revision"])
        content = await self._content(values, term.connection_id, term.canonical_name)
        domain_ids = await self._domain_ids(values.get("business_domain_ids") or [])
        content_unchanged = (
            revisions[0].definition == content["definition"]
            and revisions[0].synonyms == content["synonyms"]
            and await self._links(revisions[0].id) == content["links"]
        )
        if content_unchanged and revisions[0].status != "revoked":
            if await self.domains.ids(term.id) != set(domain_ids):
                await self.domains.replace(term.id, domain_ids)
                term.updated_at = utcnow()
                await self.session.flush()
            return await self._serialize(term)
        await self.domains.replace(term.id, domain_ids)
        term.updated_at = utcnow()
        await self._add_revision(term.id, revisions[0].number + 1, content)
        return await self._serialize(term)

    async def approve(self, term_id: UUID, expected_revision: int) -> dict[str, Any]:
        term = await self._term(term_id, lock=True)
        revisions = await self.repository.revisions(term.id)
        current = revisions[0]
        self._expected(current, expected_revision)
        if current.status != "draft":
            raise GlossaryConflictError("Chỉ có thể duyệt bản nháp hiện tại.")
        current.status = "approved"
        term.updated_at = utcnow()
        await self.session.flush()
        return await self._serialize(term)

    async def revoke(self, term_id: UUID, expected_revision: int) -> dict[str, Any]:
        term = await self._term(term_id, lock=True)
        revisions = await self.repository.revisions(term.id)
        self._expected(revisions[0], expected_revision)
        serving = self._serving(revisions)
        if serving is None:
            raise GlossaryConflictError("Thuật ngữ chưa có bản được duyệt để thu hồi.")
        term.updated_at = utcnow()
        await self._add_revision(
            term.id,
            revisions[0].number + 1,
            {
                "definition": serving.definition,
                "synonyms": list(serving.synonyms),
                "links": await self._links(serving.id),
            },
            status="revoked",
        )
        return await self._serialize(term)

    async def delete_term(self, term_id: UUID) -> None:
        term = await self._term(term_id, lock=True)
        await self.session.delete(term)
        await self.session.flush()

    async def discovery(self, connection_id: UUID) -> list[dict[str, Any]]:
        await self._connection(connection_id)
        result = []
        for term in await self.repository.list(connection_id):
            serving = self._serving(await self.repository.revisions(term.id))
            if serving is not None:
                result.append(
                    {
                        "id": term.id,
                        "name": term.canonical_name,
                        "definition": serving.definition,
                        "business_domains": await self.domains.read_one(term.id),
                        "synonyms": serving.synonyms,
                        "links": await self._live_links(term.connection_id, serving.id),
                    }
                )
        return result

    async def _content(
        self, values: dict[str, Any], connection_id: UUID, name: str
    ) -> dict[str, Any]:
        definition = values["definition"].strip()
        if not definition:
            raise GlossaryValidationError("Cần nhập định nghĩa thuật ngữ.")
        synonyms = []
        seen = {name.casefold()}
        for raw in values["synonyms"]:
            synonym = " ".join(raw.split())
            normalized = synonym.casefold()
            if not synonym or len(synonym) > 255 or normalized in seen:
                raise GlossaryValidationError("Từ đồng nghĩa trống hoặc trùng lặp.")
            seen.add(normalized)
            synonyms.append(synonym)
        links = []
        seen_links = set()
        for item in values["links"]:
            link = item if isinstance(item, dict) else item.model_dump()
            key = (link["kind"], link["id"])
            if key in seen_links:
                raise GlossaryValidationError("Liên kết thuật ngữ bị trùng.")
            seen_links.add(key)
            await self._validate_link(connection_id, *key)
            links.append({"kind": link["kind"], "id": str(link["id"])})
        links.sort(key=lambda link: (link["kind"], link["id"]))
        return {"definition": definition, "synonyms": synonyms, "links": links}

    async def _add_revision(
        self, term_id: UUID, number: int, content: dict[str, Any], status: str = "draft"
    ) -> None:
        revision = GlossaryRevision(
            term_id=term_id,
            number=number,
            definition=content["definition"],
            synonyms=content["synonyms"],
            status=status,
        )
        self.session.add(revision)
        await self.session.flush()
        for link in content["links"]:
            self.session.add(
                GlossaryLink(
                    revision_id=revision.id,
                    kind=link["kind"],
                    **{f"{link['kind']}_id": UUID(link["id"])},
                )
            )
        await self.session.flush()

    async def _links(self, revision_id: UUID) -> list[dict[str, str]]:
        links = [
            {"kind": link.kind, "id": str(getattr(link, f"{link.kind}_id"))}
            for link in await self.repository.links(revision_id)
        ]
        return sorted(links, key=lambda link: (link["kind"], link["id"]))

    async def _live_links(self, connection_id: UUID, revision_id: UUID) -> list[dict[str, str]]:
        result = []
        for link in await self._links(revision_id):
            try:
                await self._validate_link(connection_id, link["kind"], UUID(link["id"]))
            except GlossaryValidationError:
                continue
            result.append(link)
        return result

    async def _validate_link(self, connection_id: UUID, kind: str, object_id: UUID) -> None:
        if kind == "table":
            table_id = object_id
        elif kind == "column":
            column = await self.session.get(DatabaseColumn, object_id)
            table_id = column.table_id if column else None
        else:
            metric = await self.session.get(Metric, object_id)
            table_id = metric.table_id if metric and metric.is_active else None
        if table_id is None:
            raise GlossaryValidationError(
                "Liên kết phải trỏ đến bảng, cột hoặc metric còn tồn tại."
            )
        owner = await self.session.scalar(
            select(DatabaseSchema.connection_id)
            .join(DatabaseTable, DatabaseTable.schema_id == DatabaseSchema.id)
            .where(DatabaseTable.id == table_id)
        )
        if owner != connection_id:
            raise GlossaryValidationError("Liên kết không thuộc kết nối đang chọn.")

    async def _connection(self, connection_id: UUID) -> None:
        if await self.session.get(DatabaseConnection, connection_id) is None:
            raise GlossaryValidationError("Kết nối không tồn tại.")

    async def _term(self, term_id: UUID, lock: bool = False) -> GlossaryTerm:
        term = await self.repository.get(term_id, lock)
        if term is None:
            raise GlossaryNotFoundError()
        return term

    async def _domain_ids(self, domain_ids: list[UUID]) -> list[UUID]:
        if await self.domains.unknown(domain_ids):
            raise GlossaryValidationError("Miền nghiệp vụ không tồn tại.")
        return list(dict.fromkeys(domain_ids))

    @staticmethod
    def _expected(current: GlossaryRevision, expected: int) -> None:
        if current.number != expected:
            raise GlossaryConflictError()

    @staticmethod
    def _serving(revisions: list[GlossaryRevision]) -> GlossaryRevision | None:
        for revision in revisions:
            if revision.status == "revoked":
                return None
            if revision.status == "approved":
                return revision
        return None

    async def _serialize(self, term: GlossaryTerm) -> dict[str, Any]:
        revisions = await self.repository.revisions(term.id)
        return {
            "id": term.id,
            "connection_id": term.connection_id,
            "canonical_name": term.canonical_name,
            "business_domains": await self.domains.read_one(term.id),
            "current": await self._revision(revisions[0]),
            "serving": await self._revision(serving)
            if (serving := self._serving(revisions))
            else None,
            "created_at": term.created_at,
            "updated_at": term.updated_at,
        }

    async def _revision(self, revision: GlossaryRevision) -> dict[str, Any]:
        return {
            "number": revision.number,
            "status": revision.status,
            "definition": revision.definition,
            "synonyms": revision.synonyms,
            "links": await self._links(revision.id),
            "created_at": revision.created_at,
        }
