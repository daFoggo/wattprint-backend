"""Account deletion as a saga (docs/system/architecture/target.md, section 7.2).

The state lives in tb_deletion_saga and every change commits before the next call, so a crashed or
slow run is picked up by `sweep`. Each step is safe to repeat: the erase calls carry
`Idempotency-Key: <saga_id>:<service>`, Keycloak answers 404 for what is already gone."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from account_service.database import SessionLocal
from account_service.settings import settings

from ..models import DeletionSaga, HomeInvite, HomeMember, User
from ..models.model_deletion_saga import TERMINAL
from ..utils.exceptions import (
    AccountDeleteUnavailableError,
    AccountDeletingError,
    DemoUnavailableError,
    HomeHasMembersError,
    InactiveUserError,
)
from . import clients, demo

log = logging.getLogger(__name__)

POLL_S = 0.5  # between two asks of a service that is still erasing or not answering
# state -> (service called in it, state after)
STEPS = {
    "REQUESTED": ("energy", "ENERGY_ERASED"),
    "ENERGY_ERASED": ("copilot", "COPILOT_ERASED"),
    "COPILOT_ERASED": ("notification", "NOTIFICATION_ERASED"),
}
PATH = {
    "energy": "/internal/energy/users/{}/erase",
    "copilot": "/internal/users/{}/erase",
    "notification": "/internal/users/{}/erase",
}
KEYCLOAK_BACKOFF_S = demo.KEYCLOAK_BACKOFF_S
GO, WAIT, STOP = "go", "wait", "stop"  # what a step tells the loop: next now / ask again / later


async def start(db: AsyncSession, user: User) -> uuid.UUID:
    """Steps 0 and 1: checks, then the account stops working and the saga is written."""
    user_id = user.id
    if await db.scalar(
        select(DeletionSaga.id).where(
            DeletionSaga.user_id == user_id, DeletionSaga.state.notin_(TERMINAL)
        )
    ):
        raise AccountDeletingError()
    if not user.is_active:
        raise InactiveUserError
    if not settings.demo_admin_client_secret:  # checked before anything is erased
        raise AccountDeleteUnavailableError()
    member = await db.scalar(select(HomeMember).where(HomeMember.user_id == user_id))
    alone = member is not None and member.role == "owner"
    if alone:
        # Same lock as members.accept_invite: a join cannot slip in between the count and the saga.
        await db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:h, 0))"),
            {"h": str(member.home_id)},
        )
        others = await db.scalar(
            select(func.count())
            .select_from(HomeMember)
            .where(HomeMember.home_id == member.home_id, HomeMember.user_id != user_id)
        )
        if others:
            raise HomeHasMembersError()
    saga = DeletionSaga(
        user_id=user_id, home_id=member.home_id if alone else None, owner_alone=alone
    )
    db.add(saga)
    # Inactive: authz answers 403. The home's open invites answer 409 home_closing while the saga
    # is open (members.accept_invite) and work again if it is compensated.
    user.is_active = False
    try:
        await db.commit()
    except IntegrityError:  # two deletes at once: the unique index lets one in
        await db.rollback()
        raise AccountDeletingError() from None
    return saga.id


async def _touch(db, saga, *, state=None, error=None, delay_s=0) -> None:
    now = datetime.now(UTC)
    saga.state = state or saga.state
    saga.updated_at = now
    saga.next_at = now + timedelta(seconds=delay_s)
    if error:
        saga.attempts += 1
        saga.last_error = error
    await db.commit()


async def _erase(db, saga, service, nxt) -> str:
    body = {"home_id": str(saga.home_id) if saga.home_id else None, "owner_alone": saga.owner_alone}
    try:
        r = await getattr(clients, service)().request(
            "POST",
            PATH[service].format(saga.user_id),
            json=body,
            idempotency_key=f"{saga.id}:{service}",
        )
    except clients.UNAVAILABLE as e:  # down or slow: it may even have committed; ask again
        await _touch(db, saga, error=type(e).__name__)
        return WAIT
    if r.status_code == 202:  # still erasing: ask again until 200
        await _touch(db, saga)
        return WAIT
    if r.status_code < 300:
        await _touch(db, saga, state=nxt)
        return GO
    if service == "energy" and r.status_code < 500:  # a clear refusal, and nothing is lost yet
        user = await db.get(User, saga.user_id)
        user.is_active = True
        log.warning("account delete %s: energy refused (%s); compensated", saga.id, r.status_code)
        await _touch(db, saga, state="COMPENSATED", error=f"energy {r.status_code}")
        return STOP
    log.error("account delete %s: %s answered %s", saga.id, service, r.status_code)
    await _touch(db, saga, error=f"{service} {r.status_code}")
    return WAIT


async def _identity(db, saga) -> str:
    sub = await db.scalar(select(User.keycloak_sub).where(User.id == saga.user_id))
    try:
        if sub:
            async with httpx.AsyncClient(transport=demo._transport, timeout=10) as client:
                kc = demo._Keycloak(client)
                await kc.login()
                if not await kc.delete(sub):
                    raise DemoUnavailableError()
    except (httpx.HTTPError, DemoUnavailableError) as e:
        delay = KEYCLOAK_BACKOFF_S[min(saga.attempts, len(KEYCLOAK_BACKOFF_S) - 1)]
        log.warning("account delete %s: Keycloak failed: %s", saga.id, type(e).__name__)
        await _touch(db, saga, error=f"keycloak {type(e).__name__}", delay_s=delay)
        return STOP
    await _touch(db, saga, state="IDENTITY_DELETED")
    return GO


async def _forget(db, saga) -> str:
    # An invite this account used stays as a record, with nobody on it. The membership and
    # consents go with the user row (cascade).
    await db.execute(
        update(HomeInvite).where(HomeInvite.used_by == saga.user_id).values(used_by=None)
    )
    if saga.owner_alone and saga.home_id:  # the home is gone: its invites go too
        await db.execute(delete(HomeInvite).where(HomeInvite.home_id == saga.home_id))
    await db.execute(delete(User).where(User.id == saga.user_id))
    await _touch(db, saga, state="DONE")
    return STOP


async def _step(db, saga) -> str:
    if saga.state in STEPS:
        return await _erase(db, saga, *STEPS[saga.state])
    if saga.state == "NOTIFICATION_ERASED":
        return await _identity(db, saga)
    return await _forget(db, saga)  # IDENTITY_DELETED


async def run(saga_id: uuid.UUID, wait_s: float) -> str:
    """Advances the saga until it is terminal, must wait for a retry time, or `wait_s` is used up;
    returns its state. A saga another worker holds is left to it (FOR UPDATE SKIP LOCKED)."""
    try:
        async with asyncio.timeout(wait_s):  # cut mid-call is safe: every step repeats
            while True:
                async with SessionLocal() as db:
                    saga = await db.scalar(
                        select(DeletionSaga)
                        .where(DeletionSaga.id == saga_id, DeletionSaga.state.notin_(TERMINAL))
                        .with_for_update(skip_locked=True)
                    )
                    if saga is None:
                        break
                    outcome = await _step(db, saga)
                if outcome == STOP:
                    break
                if outcome == WAIT:
                    await asyncio.sleep(POLL_S)
    except TimeoutError:
        pass
    async with SessionLocal() as db:
        return await db.scalar(select(DeletionSaga.state).where(DeletionSaga.id == saga_id))


async def sweep() -> int:
    """Resumes the sagas that are open, due and untouched for `saga_stale_s`; returns how many."""
    async with SessionLocal() as db:
        ids = (
            await db.scalars(
                select(DeletionSaga.id).where(
                    DeletionSaga.state.notin_(TERMINAL),
                    DeletionSaga.next_at <= func.now(),
                    DeletionSaga.updated_at
                    <= func.now() - timedelta(seconds=settings.saga_stale_s),
                )
            )
        ).all()
    for saga_id in ids:
        await run(saga_id, settings.saga_wait_s)
    return len(ids)


async def sweeper() -> None:
    while True:
        await asyncio.sleep(settings.saga_sweep_s)
        try:
            await sweep()
        except Exception:
            log.exception("account delete sweep failed")
        try:
            await demo.sweep_guests()
        except Exception:
            log.exception("guest sweep failed")


async def delete_account(db: AsyncSession, user: User) -> tuple[str, uuid.UUID]:
    """Starts the saga and runs it for at most `saga_wait_s`: (state, saga_id); DONE means 204."""
    saga_id = await start(db, user)
    state = await run(saga_id, settings.saga_wait_s)
    if state == "COMPENSATED":  # energy refused: the account is back as it was
        raise AccountDeleteUnavailableError()
    return state, saga_id
