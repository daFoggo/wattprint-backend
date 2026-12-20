import hashlib
import secrets
import time
import uuid
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common.demo import GUEST_DOMAIN
from wattprint_common.events import emit

from ..models import DeletionSaga, HomeInvite, HomeMember, User
from ..models.model_deletion_saga import TERMINAL
from ..schemas import Invite, MemberRead
from ..utils.exceptions import (
    AlreadyHasHomeError,
    DemoHomeReadOnlyError,
    GuestCannotJoinError,
    HomeClosingError,
    HomeOwnerRequiredError,
    HomeReadOnlyError,
    InviteInvalidError,
    InviteRateLimitedError,
    MemberNotFoundError,
)

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L: it is read out and typed
CODE_LENGTH = 10
VALID = timedelta(days=7)
TRIES, TRY_WINDOW_S = 10, 900
# shortcut: counted per API process; move to the database when the API runs several workers.
_tries: dict[uuid.UUID, deque[float]] = defaultdict(deque)


def _hash(code: str) -> str:
    return hashlib.sha256(code.strip().upper().encode()).hexdigest()


def _owner(member: HomeMember) -> None:
    if member.role != "owner":
        raise HomeOwnerRequiredError


async def create_invite(db: AsyncSession, member: HomeMember, demo: bool = False) -> Invite:
    _owner(member)
    if demo:
        raise DemoHomeReadOnlyError("A demo home takes no members")
    code = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
    expires = datetime.now(UTC) + VALID
    db.add(HomeInvite(home_id=member.home_id, code_hash=_hash(code), expires_at=expires))
    await db.commit()
    return Invite(code=code, expires_at=expires)


async def accept_invite(db: AsyncSession, user: User, code: str) -> HomeMember:
    """The account joins the code's home, seeing days only. A demo visit gives way to it.

    Checks run in this order (QA report: decision table C1-C5, flow graph nodes 1-18):
    C1 demo guest 403, C2 10 tries in 15 min 429, C3 home being deleted 409,
    C4 code wrong/used/expired 404, C5 already in a home 409, else 200.
    """
    # node 1, C1: a demo guest never joins (rule 1)
    if user.email.endswith(f"@{GUEST_DOMAIN}"):
        raise GuestCannotJoinError
    user_id = user.id  # node 3
    now = time.monotonic()
    tries = _tries[user_id]
    # nodes 4-6: drop tries older than the 15-minute window
    while tries and now - tries[0] > TRY_WINDOW_S:
        tries.popleft()
    # node 7, C2: 10 tries left in the window (rule 2)
    if len(tries) >= TRIES:
        raise InviteRateLimitedError(headers={"Retry-After": str(TRY_WINDOW_S)})
    tries.append(now)
    # Same lock as the deletion saga's start: either its member count sees this join or this check
    # sees its saga, never neither.
    invited_home = await db.scalar(
        select(HomeInvite.home_id).where(HomeInvite.code_hash == _hash(code))
    )

    if invited_home:  # node 9: lock only when the code names a home (node 10)
        await db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:h, 0))"), {"h": str(invited_home)}
        )

    closing = await db.scalar(  # the saga of the home's only member is open: the home is going
        select(DeletionSaga.id)
        .join(HomeInvite, HomeInvite.home_id == DeletionSaga.home_id)
        .where(HomeInvite.code_hash == _hash(code), DeletionSaga.state.notin_(TERMINAL))
        .limit(1)
    )
    if closing:  # node 11, C3 (rule 3): checked before C5, so it wins when both are true
        raise HomeClosingError
    # One statement, so a code is used once even when two accounts send it together.
    home_id = await db.scalar(
        update(HomeInvite)
        .where(
            HomeInvite.code_hash == _hash(code),
            HomeInvite.used_at.is_(None),
            HomeInvite.expires_at > datetime.now(UTC),
        )
        .values(used_by=user_id, used_at=datetime.now(UTC))
        .returning(HomeInvite.home_id)
    )
    if home_id is None:  # node 13, C4: no row updated, the code is wrong, used or expired (rule 4)
        raise InviteInvalidError
    values = {"home_id": home_id, "role": "member", "detail": "daily"}
    joined = await db.scalar(
        insert(HomeMember)
        .values(user_id=user_id, **values)
        .on_conflict_do_update(
            index_elements=[HomeMember.user_id],
            set_=values,
            where=HomeMember.role == "viewer",
        )
        .returning(HomeMember.user_id)
    )
    # A demo viewer's row is replaced, a member or owner row is not (conflict, no update)
    if joined is None:  # node 15, C5: already in a home (rule 5)
        await db.rollback()  # the code stays unused
        raise AlreadyHasHomeError
    await db.commit()  # node 17: joined (rule 6)
    return await db.get(HomeMember, (home_id, user_id), populate_existing=True)


async def list_members(db: AsyncSession, member: HomeMember) -> list[MemberRead]:
    """The household, owner first; demo visitors are not part of it. Addresses: the owner only."""
    if member.role == "viewer":
        raise HomeReadOnlyError
    rows = await db.execute(
        select(HomeMember, User.full_name, User.email)
        .join(User, User.id == HomeMember.user_id)
        .where(HomeMember.home_id == member.home_id, HomeMember.role != "viewer")
        .order_by(HomeMember.role != "owner", HomeMember.joined_at)
    )
    return [
        MemberRead(
            user_id=m.user_id,
            name=name,
            email=email if member.role == "owner" else None,
            role=m.role,
            detail=m.detail,
        )
        for m, name, email in rows
    ]


async def _member_of(db: AsyncSession, home_id: uuid.UUID, user_id: uuid.UUID) -> HomeMember:
    found = await db.get(HomeMember, (home_id, user_id))
    if found is None or found.role != "member":
        raise MemberNotFoundError
    return found


async def set_member_detail(
    db: AsyncSession, member: HomeMember, user_id: uuid.UUID, detail: str
) -> None:
    _owner(member)
    other = await _member_of(db, member.home_id, user_id)
    cut = detail == "daily" and other.detail != "daily"
    other.detail = detail
    if cut:  # energy forgets their fine watches, copilot their conversations (core consumers)
        await emit(
            db,
            "account.member.changed",
            {"home_id": member.home_id, "user_id": user_id, "detail": detail},
        )
    await db.commit()


async def _remove(db: AsyncSession, home_id: uuid.UUID, user_id: uuid.UUID) -> None:
    """The membership and what the person made of this home: nothing keeps sending it to them."""
    await db.execute(
        delete(HomeMember).where(HomeMember.home_id == home_id, HomeMember.user_id == user_id)
    )
    await emit(db, "account.member.removed", {"home_id": home_id, "user_id": user_id})
    await db.commit()


async def remove_member(db: AsyncSession, member: HomeMember, user_id: uuid.UUID) -> None:
    _owner(member)
    await _member_of(db, member.home_id, user_id)
    await _remove(db, member.home_id, user_id)


async def leave(db: AsyncSession, member: HomeMember) -> None:
    if member.role != "member":  # an owner deletes the account instead; a visitor just moves on
        raise HomeReadOnlyError("Only a member can leave a home")
    await _remove(db, member.home_id, member.user_id)
