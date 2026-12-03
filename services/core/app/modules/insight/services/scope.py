from sqlalchemy import delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import ScopeToken


async def issue_scope_token(s: AsyncSession, home_id, detail: str) -> ScopeToken:
    """A 5-minute token naming the one home text2sql may read; committed, it is read elsewhere."""
    token = ScopeToken(home_id=home_id, detail=detail)
    s.add(token)
    await s.commit()
    await s.refresh(token)  # the 5 minutes come from the column default
    return token


async def prune_scope_tokens(s: AsyncSession) -> None:
    await s.execute(delete(ScopeToken).where(ScopeToken.expires_at < func.now()))
