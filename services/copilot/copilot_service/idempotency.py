"""What the erase endpoint needs: its body, the required header and the Idempotency-Key bookkeeping
in tb_idempotency (the same rows and wording as core's app/common/erase.py, a copy: the services
share no code but libs)."""

import json
import uuid
from typing import Annotated

from fastapi import Header
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# shortcut: a run that died keeps 'running' until this old; then the next call with its key runs it.
STALE = "15 minutes"
IdempotencyKey = Annotated[str, Header(min_length=1)]


class EraseBody(BaseModel):
    home_id: uuid.UUID | None = None
    owner_alone: bool = False


async def begin(db: AsyncSession, key: str, scope: str) -> str:
    """'run' when this call owns the work (a new key, a failed run, a run that died), else the
    state of the call that does: 'running' or 'done'."""
    won = await db.scalar(
        text(
            "INSERT INTO public.tb_idempotency AS i (key, scope, status) "
            "VALUES (:k, :s, 'running') ON CONFLICT (key) DO UPDATE "
            "SET status = 'running', created_at = now(), finished_at = NULL "
            "WHERE i.status = 'failed' "
            f"OR (i.status = 'running' AND i.created_at < now() - interval '{STALE}') "
            "RETURNING key"
        ),
        {"k": key, "s": scope},
    )
    if won:
        await db.commit()
        return "run"
    return await db.scalar(
        text("SELECT status FROM public.tb_idempotency WHERE key = :k"), {"k": key}
    )


async def finish(db: AsyncSession, key: str, status: str, result: dict | None = None) -> None:
    """Close the call; `result` is kept to replay on the same key."""
    await db.execute(
        text(
            "UPDATE public.tb_idempotency SET status = :t, finished_at = now(), "
            "result = CAST(:r AS jsonb) WHERE key = :k"
        ),
        {"k": key, "t": status, "r": None if result is None else json.dumps(result)},
    )
    await db.commit()
