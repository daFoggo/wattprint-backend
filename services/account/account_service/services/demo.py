import hmac
import logging
import secrets
import time
from collections import defaultdict, deque
from datetime import timedelta

import httpx
import jwt
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool
from wattprint_common.base_model import utcnow
from wattprint_common.demo import GUEST_DOMAIN, demo_home_entries
from wattprint_common.events import emit

from account_service.database import SessionLocal
from account_service.settings import settings

from ..models import GuestProvision, HomeInvite, HomeMember, User
from ..schemas.schema_demo import DemoDevice, DemoHome, DemoTokens
from ..schemas.schema_home import HomeRead
from ..utils.exceptions import (
    DemoForbiddenError,
    DemoFullError,
    DemoHomeNotFoundError,
    DemoInvalidGrantError,
    DemoNotForMembersError,
    DemoRateLimitedError,
    DemoUnavailableError,
)
from .home import read_home
from .token import decode_access_token
from .user import provision_user

log = logging.getLogger(__name__)

# The dashboard verifies `azp` against its own client and refreshes with that client's secret.
CLIENT_ID = "wattprint-web"
ADMIN_CLIENT_ID = "wattprint-demo-admin"
_transport: httpx.AsyncBaseTransport | None = None  # tests put a MockTransport here

# Every guest is a real Keycloak account: they live a day, at most GUESTS_MAX at once, and are made
# at most GUESTS_PER_MINUTE a minute (GUESTS_PER_VISITOR per address the dashboard names).
# shortcut: the per-minute windows count per API process (N workers allow N times as much); move
# them to the database or Redis when the API runs several workers.
GUEST_TTL = timedelta(hours=24)
GUESTS_MAX = 500
# The mobile route takes no secret: its guests may only fill this much of GUESTS_MAX.
MOBILE_GUESTS_MAX = 100
GUESTS_PER_MINUTE = 20
GUESTS_PER_VISITOR = 5
PURGE_BATCH = 50
KEYCLOAK_BACKOFF_S = (60, 300, 900, 3600)  # 1 minute to 1 hour
_ALL = ""  # the global window's key; a visitor's key is their address
_sessions: defaultdict[str, deque[float]] = defaultdict(deque)


def _quota(visitor: str) -> None:
    now = time.monotonic()
    for key in [k for k, q in _sessions.items() if k != _ALL and (not q or now - q[-1] > 60)]:
        del _sessions[key]  # visitors idle for a minute: keeps the map as small as the traffic
    windows = [(_ALL, GUESTS_PER_MINUTE)]
    if visitor:  # unknown address (no proxy headers): only the global cap applies
        windows.append((visitor, GUESTS_PER_VISITOR))
    for key, cap in windows:
        q = _sessions[key]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= cap:
            raise DemoRateLimitedError(headers={"Retry-After": "60"})
    for key, _ in windows:
        _sessions[key].append(now)


async def _homes(db: AsyncSession) -> list[tuple[DemoHome, str]]:
    """(home, owner email) for each toml home whose owner is a member of a home."""
    homes = demo_home_entries()
    emails = [h["owner"]["email"].lower() for h in homes]
    seeded = set(
        await db.scalars(
            select(User.email)
            .join(HomeMember, HomeMember.user_id == User.id)
            .where(User.email.in_(emails))
        )
    )
    return [
        (
            DemoHome(
                key=str(h.get("key", h["house"])),
                house=h["house"],
                name=h.get("name", f"REFIT House {h['house']}"),
                devices=[
                    DemoDevice(label=label, name=name)
                    for label, name in h["devices"].items()
                    if label != "Other"
                ],
            ),
            email,
        )
        for h, email in zip(homes, emails, strict=True)
        if email in seeded
    ]


async def demo_homes(db: AsyncSession) -> list[DemoHome]:
    return [home for home, _ in await _homes(db)]


async def view_demo_home(db: AsyncSession, user: User, key: str) -> HomeRead:
    """Makes the account a read-only viewer of that demo home (moving its one viewer row there)."""
    email = next((e for home, e in await _homes(db) if home.key == key), None)
    if email is None:
        raise DemoHomeNotFoundError()
    home_id = await db.scalar(
        select(HomeMember.home_id)
        .join(User, User.id == HomeMember.user_id)
        .where(User.email == email, HomeMember.role == "owner")
    )
    if home_id is None:
        raise DemoHomeNotFoundError()
    # One statement, so two tabs cannot both insert: a viewer row moves, a member row stays.
    moved = await db.execute(
        insert(HomeMember)
        .values(home_id=home_id, user_id=user.id, role="viewer")
        .on_conflict_do_update(
            index_elements=[HomeMember.user_id],
            set_={"home_id": home_id},
            where=HomeMember.role == "viewer",
        )
        .returning(HomeMember.home_id)
    )
    if moved.scalar() is None:
        raise DemoNotForMembersError()
    await db.commit()
    return await read_home(home_id, "viewer", "full")


class _Keycloak:
    """The realm's admin API as the service account, plus the web client's password grant."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self.client = client
        self.users = (
            settings.token_url.split("/protocol/")[0].replace("/realms/", "/admin/realms/", 1)
            + "/users"
        )
        self.auth: dict[str, str] = {}

    async def login(self) -> None:
        r = await self.client.post(
            settings.token_url,
            data={
                "grant_type": "client_credentials",
                "client_id": ADMIN_CLIENT_ID,
                "client_secret": settings.demo_admin_client_secret,
            },
        )
        if r.status_code != 200:
            log.warning("demo guest: admin client refused (%s)", r.status_code)
            raise DemoUnavailableError()
        self.auth = {"Authorization": f"Bearer {r.json()['access_token']}"}

    async def create(self, email: str, password: str) -> str:
        r = await self.client.post(
            self.users,
            headers=self.auth,
            json={
                "username": email,
                "email": email,
                "firstName": "Khách",
                "lastName": "demo",
                "enabled": True,
                "emailVerified": True,
                "credentials": [{"type": "password", "value": password, "temporary": False}],
            },
        )
        if r.status_code != 201:
            # Status only: Keycloak's error body can echo the username, an e-mail (D9-5).
            log.warning("demo guest: user not created (%s)", r.status_code)
            raise DemoUnavailableError()
        return r.headers["Location"].rsplit("/", 1)[-1]

    async def delete(self, sub: str) -> bool:
        r = await self.client.delete(f"{self.users}/{sub}", headers=self.auth)
        if r.status_code in (204, 404):  # 404: already gone
            return True
        # Left in place, expired guests would fill the cap unseen.
        log.warning("demo guest: Keycloak refused deleting %s (%s)", sub, r.status_code)
        return False

    async def remove(self, username: str, sub: str | None = None) -> bool:
        """Deletes the account by sub, or by username when the sub is unknown (none found: gone)."""
        subs = [sub] if sub else await self._find(username)
        return all([await self.delete(s) for s in subs])

    async def _find(self, username: str) -> list[str]:
        r = await self.client.get(
            self.users, params={"username": username, "exact": "true"}, headers=self.auth
        )
        if r.status_code != 200:
            log.warning("demo guest: Keycloak lookup refused (%s)", r.status_code)
            raise DemoUnavailableError()
        return [u["id"] for u in r.json()]

    async def grant(self, email: str, password: str) -> DemoTokens:
        r = await self.client.post(
            settings.token_url,
            data={
                "grant_type": "password",
                "client_id": CLIENT_ID,
                "client_secret": settings.wattprint_web_client_secret,
                "username": email,
                "password": password,
                "scope": "openid profile email roles",
            },
        )
        if r.status_code != 200:
            log.warning("demo guest: grant refused (%s)", r.status_code)
            raise DemoUnavailableError()
        return DemoTokens.model_validate(r.json())


async def _drop(db: AsyncSession, username: str) -> None:
    """The guest's profile (cascades its data) and its provision row; the caller commits."""
    # An invite a guest used (none can now) stays as a record, with nobody on it.
    ids = select(User.id).where(User.email == username)
    await db.execute(update(HomeInvite).where(HomeInvite.used_by.in_(ids)).values(used_by=None))
    await db.execute(delete(User).where(User.email == username))
    await db.execute(delete(GuestProvision).where(GuestProvision.username == username))


async def _undo(db: AsyncSession, kc: _Keycloak, username: str, sub: str | None) -> None:
    """Backwards out of a failed step 2-3. Never raises: the caller's error stays the outcome.
    When Keycloak cannot be reached or refuses, the row becomes ORPHAN and the sweep finishes."""
    try:
        await db.rollback()
        gone = await kc.remove(username, sub)
    except Exception as e:
        log.warning("demo guest: undo failed: %s", type(e).__name__)
        gone = False
    try:
        if gone:
            await _drop(db, username)
        else:
            await db.execute(
                update(GuestProvision)
                .where(GuestProvision.username == username)
                .values(state="ORPHAN", sub=sub, updated_at=utcnow())
            )
        await db.commit()
    except Exception:
        log.exception("demo guest: undo of %s not recorded", sub or "an account")


async def sweep_guests() -> int:
    """ORPHAN and EXPIRING guests: delete in Keycloak (404 is success), then the rows. Guests past
    their day become EXPIRING with the account.guest.expired event in the same transaction.
    A refusal keeps the row for a later try with backoff. Returns how many rows it settled."""
    async with SessionLocal() as db:
        late = GuestProvision.expires_at <= func.now()
        expired = await db.scalars(
            select(GuestProvision)
            .where(GuestProvision.state == "ACTIVE", late)
            .limit(PURGE_BATCH)
            .with_for_update(skip_locked=True)
        )
        for row in expired.all():
            row.state, row.next_at, row.updated_at = "EXPIRING", utcnow(), utcnow()
            await emit(db, "account.guest.expired", {"user_id": row.user_id})
        await db.commit()
        due = (
            await db.scalars(
                select(GuestProvision)
                .where(
                    GuestProvision.state.in_(("ORPHAN", "EXPIRING")),
                    GuestProvision.next_at <= func.now(),
                )
                .limit(PURGE_BATCH)
                .with_for_update(skip_locked=True)
            )
        ).all()
        done = 0
        async with httpx.AsyncClient(transport=_transport, timeout=10) as client:
            kc: _Keycloak | None = _Keycloak(client)
            try:
                await kc.login()
            except httpx.HTTPError, DemoUnavailableError:
                kc = None
            for row in due:
                try:
                    gone = kc is not None and await kc.remove(row.username, row.sub)
                except httpx.HTTPError, DemoUnavailableError:
                    gone = False
                if gone:
                    await _drop(db, row.username)
                    done += 1
                    continue
                delay = KEYCLOAK_BACKOFF_S[min(row.attempts, len(KEYCLOAK_BACKOFF_S) - 1)]
                row.attempts += 1
                row.updated_at = utcnow()
                row.next_at = utcnow() + timedelta(seconds=delay)
        await db.commit()
        return done


async def create_guest(
    db: AsyncSession, key: str, *, visitor: str, secret: str = "", channel: str = "web"
) -> DemoTokens:
    """A new guest account, viewer of that demo home, signed in through the web client (its tokens).
    `web` must send that client's secret; `mobile` cannot keep one and has its own cap."""
    if not settings.wattprint_web_client_secret or not settings.demo_admin_client_secret:
        raise DemoUnavailableError()
    if channel != "mobile" and not hmac.compare_digest(
        secret.encode(), settings.wattprint_web_client_secret.encode()
    ):
        raise DemoForbiddenError()
    if not any(home.key == key for home, _ in await _homes(db)):
        raise DemoHomeNotFoundError()
    _quota(visitor)
    email = f"guest-{secrets.token_hex(6)}@{GUEST_DOMAIN}"
    # Never stored or returned: the account is only ever used through the tokens below.
    password = secrets.token_urlsafe(24) + "Aa1!"
    try:
        async with httpx.AsyncClient(transport=_transport, timeout=10) as client:
            kc = _Keycloak(client)
            await kc.login()
            alive = (
                select(func.count())
                .select_from(GuestProvision)
                .where(GuestProvision.state.in_(("PROVISIONING", "ACTIVE")))
            )
            if await db.scalar(alive) >= GUESTS_MAX:
                raise DemoFullError()
            if (
                channel == "mobile"
                and await db.scalar(alive.where(GuestProvision.channel == "mobile"))
                >= MOBILE_GUESTS_MAX
            ):
                raise DemoFullError()
            db.add(
                GuestProvision(username=email, channel=channel)
            )  # before Keycloak: a lost reply stays findable
            await db.commit()
            sub = None
            try:
                sub = await kc.create(email, password)
                tokens = await kc.grant(email, password)
                claims = await run_in_threadpool(decode_access_token, tokens.access_token)
                user = await provision_user(db, claims)
                user_id = user.id
                await view_demo_home(db, user, key)
                await db.execute(
                    update(GuestProvision)
                    .where(GuestProvision.username == email)
                    .values(
                        state="ACTIVE",
                        sub=sub,
                        user_id=user_id,
                        expires_at=utcnow() + GUEST_TTL,
                        updated_at=utcnow(),
                    )
                )
                await db.commit()
            except BaseException:
                await _undo(db, kc, email, sub)
                raise
    except (httpx.HTTPError, jwt.PyJWTError) as e:  # Keycloak down, or its token or keys refused
        log.warning("demo guest: Keycloak failed: %s", e)
        raise DemoUnavailableError() from e
    return tokens


async def _require_guest(db: AsyncSession, refresh_token: str) -> None:
    """Refuses anything but a live guest's token, before Keycloak sees it: refreshing rotates the
    token, so a real account's must never get there. The `sub` is read unverified, to filter only;
    Keycloak still checks the signature."""
    try:
        sub = jwt.decode(refresh_token, options={"verify_signature": False}).get("sub")
    except jwt.PyJWTError:
        raise DemoInvalidGrantError() from None
    if not isinstance(sub, str) or not await db.scalar(
        select(GuestProvision.id).where(GuestProvision.sub == sub, GuestProvision.state == "ACTIVE")
    ):
        raise DemoInvalidGrantError()
    if not settings.wattprint_web_client_secret:
        raise DemoUnavailableError()


async def _web_client_post(url: str, form: dict[str, str]) -> httpx.Response:
    """A call about a guest's session as the web client, which issued it."""
    form = {
        **form,
        "client_id": CLIENT_ID,
        "client_secret": settings.wattprint_web_client_secret,
    }
    try:
        async with httpx.AsyncClient(transport=_transport, timeout=10) as client:
            r = await client.post(url, data=form)
    except httpx.HTTPError as e:
        log.warning("demo guest: Keycloak failed: %s", type(e).__name__)
        raise DemoUnavailableError() from e
    if r.is_success:
        return r
    # Only invalid_grant ends the app's session; anything else (our secret, Keycloak) is 503.
    if r.status_code == 400 and "invalid_grant" in r.text:
        raise DemoInvalidGrantError()
    log.warning("demo guest: session call refused (%s)", r.status_code)
    raise DemoUnavailableError()


async def refresh_guest(db: AsyncSession, refresh_token: str) -> DemoTokens:
    await _require_guest(db, refresh_token)
    r = await _web_client_post(
        settings.token_url, {"grant_type": "refresh_token", "refresh_token": refresh_token}
    )
    return DemoTokens.model_validate(r.json())


async def logout_guest(db: AsyncSession, refresh_token: str) -> None:
    await _require_guest(db, refresh_token)
    url = settings.token_url.removesuffix("/token") + "/logout"
    await _web_client_post(url, {"refresh_token": refresh_token})
