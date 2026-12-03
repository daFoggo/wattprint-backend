import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common import outbound
from wattprint_common.identity import require_service_key

from app.common.erase import EraseBody, IdempotencyKey, begin, finish
from app.database import SessionLocal
from app.dependencies import DbSession
from app.modules.home.api import erase_home
from app.modules.insight.api import forget_user

log = logging.getLogger("core.erase")

# Temporary prefix: ENERGY_URL points here until the energy service (M4) has its own app.
router = APIRouter(
    prefix="/internal/energy",
    tags=["internal"],
    include_in_schema=False,
    dependencies=[require_service_key],
)


async def erase_energy(
    db: AsyncSession, user_id: uuid.UUID, home_id: uuid.UUID | None, owner_alone: bool
) -> None:
    """The user's alerts, plans and verdicts; when they were the home's only member, the home too.
    Every step is safe to repeat."""
    await forget_user(db, user_id)
    if not (owner_alone and home_id):
        await db.commit()
        return
    await db.execute(
        text(
            "INSERT INTO public.tb_erased_home (home_id, before) VALUES (:h, NULL) "
            "ON CONFLICT (home_id) WHERE before IS NULL DO NOTHING"
        ),
        {"h": home_id},
    )
    await db.commit()
    await erase_home(db, home_id)  # commits


async def _work(key: str, user_id: uuid.UUID, body: EraseBody) -> None:
    async with SessionLocal() as db:
        try:
            await erase_energy(db, user_id, body.home_id, body.owner_alone)
        except Exception:
            log.exception("energy erase %s failed", key)
            await db.rollback()
            await finish(db, key, "failed")
        else:
            await finish(db, key, "done")


@router.get("/outbound")
async def read_outbound(user_id: uuid.UUID) -> list[dict]:
    """What this service sent out for one user in the last 30 days (account merges the lists)."""
    return await outbound.recent(user_id)


@router.post("/users/{user_id}/erase", status_code=202, summary="Erase a user's energy data")
async def erase(
    user_id: uuid.UUID,
    body: EraseBody,
    idempotency_key: IdempotencyKey,
    db: DbSession,
    response: Response,
    background: BackgroundTasks,
) -> dict:
    """202 while the background task runs (also for a repeat of a running call), 200 once done;
    a failed run is run again by the next call with the same key."""
    state = await begin(db, idempotency_key, "energy")
    if state == "run":
        background.add_task(_work, idempotency_key, user_id, body)
        state = "running"
    elif state == "done":
        response.status_code = 200
    return {"status": state}
