from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.chat_checkpoint import ChatCheckpoint


class ChatCheckpointRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def locked(self, checkpoint_id: UUID, now: datetime) -> ChatCheckpoint | None:
        return await self.session.scalar(
            select(ChatCheckpoint)
            .where(ChatCheckpoint.id == checkpoint_id, ChatCheckpoint.expires_at > now)
            .with_for_update()
        )

    async def add(self, checkpoint: ChatCheckpoint) -> None:
        self.session.add(checkpoint)
        await self.session.flush()

    async def remove(self, checkpoint: ChatCheckpoint) -> None:
        await self.session.delete(checkpoint)
        await self.session.flush()

    async def purge_expired(self, now: datetime) -> int:
        result = await self.session.execute(
            delete(ChatCheckpoint).where(ChatCheckpoint.expires_at <= now)
        )
        return result.rowcount or 0
