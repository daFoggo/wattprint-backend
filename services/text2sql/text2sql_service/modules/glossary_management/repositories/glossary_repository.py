from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import GlossaryLink, GlossaryRevision, GlossaryTerm


class GlossaryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, term_id: UUID, lock: bool = False) -> GlossaryTerm | None:
        statement = select(GlossaryTerm).where(GlossaryTerm.id == term_id)
        return await self.session.scalar(statement.with_for_update() if lock else statement)

    async def list(self, connection_id: UUID) -> list[GlossaryTerm]:
        return list(
            await self.session.scalars(
                select(GlossaryTerm)
                .where(GlossaryTerm.connection_id == connection_id)
                .order_by(GlossaryTerm.canonical_name, GlossaryTerm.id)
            )
        )

    async def find_name(self, connection_id: UUID, normalized_name: str) -> GlossaryTerm | None:
        return await self.session.scalar(
            select(GlossaryTerm).where(
                GlossaryTerm.connection_id == connection_id,
                GlossaryTerm.normalized_name == normalized_name,
            )
        )

    async def revisions(self, term_id: UUID) -> list[GlossaryRevision]:
        return list(
            await self.session.scalars(
                select(GlossaryRevision)
                .where(GlossaryRevision.term_id == term_id)
                .order_by(GlossaryRevision.number.desc())
            )
        )

    async def links(self, revision_id: UUID) -> list[GlossaryLink]:
        return list(
            await self.session.scalars(
                select(GlossaryLink)
                .where(GlossaryLink.revision_id == revision_id)
                .order_by(GlossaryLink.kind, GlossaryLink.id)
            )
        )
