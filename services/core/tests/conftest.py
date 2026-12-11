import asyncio
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings

# Tests that go through the app's own engine (API tests) must never write to the dev database:
# point the settings at "<db>_test" (or TEST_DATABASE_URL) before app.database builds its engine.
_dev = make_url(settings.database_url)
settings.database_url = os.environ.get("TEST_DATABASE_URL") or (
    _dev
    if _dev.database.endswith("_test")  # tests/contract/conftest.py loads this file a second time
    else _dev.set(database=f"{_dev.database}_test")
).render_as_string(hide_password=False)
os.environ["DATABASE_URL"] = settings.database_url  # alembic subprocesses read it
if settings.copilot_database_url:  # custom watch queries: the same test database
    settings.copilot_database_url = (
        make_url(settings.copilot_database_url)
        .set(database=make_url(settings.database_url).database)
        .render_as_string(hide_password=False)
    )

if settings.notification_database_url:  # the notification service's database: also <db>_test
    _n = make_url(settings.notification_database_url)
    if not _n.database.endswith("_test"):
        _n = _n.set(database=f"{_n.database}_test")
    settings.notification_database_url = _n.render_as_string(hide_password=False)
    os.environ["NOTIFICATION_DATABASE_URL"] = settings.notification_database_url

from app.database import engine as _app_engine  # noqa: E402

# An import above this file's switch (anything that imports app.database) would have bound the dev
# database: stop here rather than write test rows into it.
assert _app_engine.url.database == make_url(settings.database_url).database, _app_engine.url

from app.main import app  # noqa: E402


async def _ensure_test_database(db_url: str) -> None:
    url = make_url(db_url)
    admin = create_async_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        async with admin.connect() as c:
            exists = await c.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}
            )
            if not exists:
                await c.execute(text(f'CREATE DATABASE "{url.database}"'))
            # Test data may be lost on a crash: commits skip the WAL flush (slow shared disk).
            await c.execute(text(f'ALTER DATABASE "{url.database}" SET synchronous_commit = off'))
    finally:
        await admin.dispose()


# The account service's tables as core's tests see them: the headers the gateway would send
# (`_as_gateway`), the membership route (`_account_answers`), `make_member`. Energy's database no
# longer holds the real ones (account owns them in its own), so the test database gets these
# minimal stand-ins, with no index beyond the keys. shortcut: the columns the tests use, no more.
_ACCOUNT_STUBS = (
    """CREATE TABLE IF NOT EXISTS public.tb_users (
        id uuid DEFAULT uuidv7() PRIMARY KEY,
        email varchar(320) NOT NULL UNIQUE,
        full_name varchar(255),
        keycloak_sub varchar(255) UNIQUE
    )""",
    # the columns account's models read when it runs on this database (tests/contract)
    "ALTER TABLE public.tb_users ADD COLUMN IF NOT EXISTS is_active boolean NOT NULL DEFAULT true",
    "ALTER TABLE public.tb_users "
    "ADD COLUMN IF NOT EXISTS created_at timestamptz NOT NULL DEFAULT now()",
    """CREATE TABLE IF NOT EXISTS public.tb_home_member (
        home_id uuid NOT NULL REFERENCES public.tb_home (id) ON DELETE CASCADE,
        user_id uuid NOT NULL UNIQUE REFERENCES public.tb_users (id) ON DELETE CASCADE,
        role varchar(16) NOT NULL DEFAULT 'member',
        detail varchar(8) NOT NULL DEFAULT 'full',
        PRIMARY KEY (home_id, user_id)
    )""",
    """CREATE TABLE IF NOT EXISTS public.tb_consent (
        id uuid DEFAULT uuidv7() PRIMARY KEY,
        user_id uuid NOT NULL REFERENCES public.tb_users (id) ON DELETE CASCADE,
        purpose varchar(16) NOT NULL,
        granted boolean NOT NULL,
        version varchar(32) NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now()
    )""",
)


async def _create_account_stubs(db_url: str) -> None:
    eng = create_async_engine(db_url)
    try:
        async with eng.begin() as c:
            for ddl in _ACCOUNT_STUBS:
                await c.execute(text(ddl))
    finally:
        await eng.dispose()


def pytest_configure(config):
    # Round trips of applied revisions are off by default; `-m migrations` runs them.
    config.addinivalue_line("markers", "migrations: downgrade/upgrade round trip of revisions")
    if config.option.markexpr == "not audit":  # the pyproject default, no -m given
        config.option.markexpr = "not audit and not migrations"
    asyncio.run(_ensure_test_database(settings.database_url))
    env = {k: v for k, v in os.environ.items() if not k.endswith("_DB_PASSWORD")}
    env["SEED_REFIT"] = "0"
    _migrate(["alembic", "upgrade", "head"], env)
    asyncio.run(_create_account_stubs(settings.database_url))


def _migrate(args: list[str], env: dict[str, str], cwd: Path | None = None) -> None:
    proc = subprocess.run(
        [sys.executable, "-m", *args],
        cwd=cwd or Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"migrating the test database failed:\n{proc.stdout}\n{proc.stderr}")


_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(autouse=True)
def no_telegram(monkeypatch):
    """The container holds the real bot token: no test may message the maintainers' chat."""
    monkeypatch.setattr(settings, "feedback_telegram_token", "")
    monkeypatch.setattr(settings, "feedback_telegram_chat", "")


@pytest.fixture
def make_token():
    def make(*, sub=None, email=None, roles=(), key=_KEY, **overrides) -> str:
        now = int(time.time())
        claims = {
            "sub": str(uuid.uuid4()) if sub is None else sub,
            "email": f"user-{uuid.uuid4().hex[:8]}@example.com" if email is None else email,
            "name": "Test User",
            "typ": "Bearer",
            "azp": settings.client_id_list[0],
            "iss": settings.keycloak_issuer,
            "aud": settings.keycloak_audience,
            "iat": now,
            "exp": now + 300,
            "realm_access": {"roles": list(roles)},
        }
        claims.update(overrides)
        return jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test"})

    make.other_key = _OTHER_KEY
    return make


async def _as_gateway(request):
    """What Envoy's ext_authz and the account service do, for tests: a request with a valid token
    goes on with the account's X-* headers, computed from the rows now in the database (so a test
    that changes a membership sees it on its next request); the account is created on first
    sight. Core imports no account code, so this is plain SQL. Anything else is sent as it is."""
    from app.database import SessionLocal

    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer ") or "x-gateway-key" in request.headers:
        return
    try:
        claims = jwt.decode(
            auth[7:],
            _KEY.public_key(),
            algorithms=["RS256"],
            audience=settings.keycloak_audience,
            issuer=settings.keycloak_issuer,
        )
    except jwt.PyJWTError:
        return
    if claims.get("typ") != "Bearer" or claims.get("azp") not in settings.client_id_list:
        return
    async with SessionLocal() as s, s.begin():
        email = (claims.get("email") or "").lower()
        row = (
            await s.execute(
                text(
                    "INSERT INTO public.tb_users (keycloak_sub, email, full_name) "
                    "VALUES (:sub, :e, :n) ON CONFLICT (keycloak_sub) DO UPDATE "
                    "SET keycloak_sub = EXCLUDED.keycloak_sub RETURNING id"
                ),
                {"sub": claims["sub"], "e": email, "n": claims.get("name")},
            )
        ).first()
        member = (
            await s.execute(
                text("SELECT home_id, role, detail FROM public.tb_home_member WHERE user_id = :u"),
                {"u": row.id},
            )
        ).first()
        from wattprint_common.demo import demo_home_entries

        owners = [h["owner"]["email"].lower() for h in demo_home_entries()]
        demo = bool(
            member
            and await s.scalar(
                text(
                    "SELECT 1 FROM public.tb_home_member m JOIN public.tb_users u "
                    "ON u.id = m.user_id WHERE m.home_id = :h AND u.email = ANY(:o)"
                ),
                {"h": member.home_id, "o": owners},
            )
        )
    none = "none"
    del request.headers["authorization"]
    request.headers.update(
        {
            "x-gateway-key": settings.gateway_key,
            "x-account-id": str(row.id),
            "x-home-id": str(member.home_id) if member else none,
            "x-home-role": member.role if member else none,
            "x-home-detail": member.detail if member else none,
            "x-home-demo": "true" if demo else "false",
            "x-home-owner": "true" if member and member.role == "owner" else "false",
            "x-consents": "none",
            "x-user-roles": ",".join(claims.get("realm_access", {}).get("roles", [])) or none,
        }
    )


@pytest.fixture(autouse=True)
def gateway_trusted(monkeypatch):
    """Core reads who calls from the gateway's headers only (home/dependencies.py)."""
    monkeypatch.setattr(settings, "trust_gateway_headers", True)
    monkeypatch.setattr(settings, "gateway_key", "gw-test-key")


async def _account_answers(request: httpx.Request) -> httpx.Response:
    """The account service's two internal routes core calls (membership, recipients), answered from
    the shared database in plain SQL: core's tests run without the account service."""
    from wattprint_common.outbound import consented_sql

    from app.database import SessionLocal

    parts = request.url.path.split("/")
    async with SessionLocal() as s:
        if parts[-1] == "membership":  # /internal/users/{id}/membership?home_id=
            home = request.url.params.get("home_id")
            row = (
                await s.execute(
                    text(
                        "SELECT role, detail, home_id FROM public.tb_home_member "
                        "WHERE user_id = :u AND (CAST(:h AS uuid) IS NULL OR home_id = :h)"
                    ),
                    {"u": parts[-2], "h": home},
                )
            ).first()
            if row is None:
                return httpx.Response(404, json={"code": "membership_not_found"})
            return httpx.Response(
                200, json={"role": row.role, "detail": row.detail, "home_id": str(row.home_id)}
            )
        if parts[-1] == "recipients":  # /internal/homes/{id}/recipients
            # Like the real route: every member, with the mail consent as a flag (not a filter).
            rows = await s.execute(
                text(
                    "SELECT u.id AS user_id, m.role, "
                    f"{consented_sql('u.id', 'email')} AS email_consent "
                    "FROM public.tb_home_member m "
                    "JOIN public.tb_users u ON u.id = m.user_id WHERE m.home_id = :h"
                ),
                {"h": parts[-2]},
            )
            return httpx.Response(
                200,
                json={
                    "members": [
                        {
                            "user_id": str(r.user_id),
                            "role": r.role,
                            "email_consent": bool(r.email_consent),
                        }
                        for r in rows
                    ]
                },
            )
    return httpx.Response(404)


@pytest.fixture(autouse=True)
def account_in_process(monkeypatch):
    """Core's calls to the account service are answered by `_account_answers`."""
    from app.common import membership

    monkeypatch.setattr(settings, "internal_service_key", "svc-key")
    monkeypatch.setattr(membership, "transport", httpx.MockTransport(_account_answers))
    membership.reset()
    yield
    membership.reset()


@pytest.fixture
def deliver_events():
    """The broker's job: hand the pending account.member.* outbox rows to core's consumer
    (through the inbox, so a row seen twice acts once). Also forgets the 30 s membership cache,
    as if the time had passed. Returns how many rows it handed over."""

    async def deliver() -> int:
        import json

        from wattprint_common import events

        from app import consumers
        from app.common import membership
        from app.database import SessionLocal

        async with SessionLocal() as s:
            rows = (
                await s.execute(
                    text(
                        "SELECT payload::text AS p FROM public.tb_outbox "
                        "WHERE routing_key LIKE 'account.member.%' ORDER BY created_at"
                    )
                )
            ).all()
        for row in rows:
            body = json.loads(row.p)
            await events.handle_message(
                SessionLocal,
                consumers.ENERGY,
                uuid.UUID(body["event_id"]),
                body,
                consumers.energy_member,
            )
        membership.reset()
        return len(rows)

    return deliver


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        event_hooks={"request": [_as_gateway]},
    ) as c:
        yield c


@pytest.fixture
async def make_member(make_token):
    """Factory: a signed-in user who is `role` of a home (a new one, or `home_id`); cleaned up.
    The account rows are written directly (core has no account code); the gateway hook above
    turns the token into headers."""
    from app.database import SessionLocal

    homes: list = []

    async def make(role: str = "owner", home_id=None, consent=("wappi", "voice"), **home_cols):
        sub = str(uuid.uuid4())
        token = make_token(sub=sub)
        email = jwt.decode(token, options={"verify_signature": False})["email"]
        async with SessionLocal() as s, s.begin():
            user_id = await s.scalar(
                text(
                    "INSERT INTO public.tb_users (keycloak_sub, email, full_name) "
                    "VALUES (:s, :e, 'Test User') RETURNING id"
                ),
                {"s": sub, "e": email},
            )
            if home_id is None:
                cols = {"name": "Test home", **home_cols}
                home_id = await s.scalar(
                    text(
                        f"INSERT INTO public.tb_home ({', '.join(cols)}) "
                        f"VALUES ({', '.join(':' + k for k in cols)}) RETURNING id"
                    ),
                    cols,
                )
                homes.append(home_id)
            await s.execute(
                text(
                    "INSERT INTO public.tb_home_member (home_id, user_id, role) VALUES (:h, :u, :r)"
                ),
                {"h": home_id, "u": user_id, "r": role},
            )
            from wattprint_common import outbound  # here: importing it at the top binds the dev DB

            for purpose in consent:  # agreed, so tests of other behaviour reach the assistant
                await s.execute(
                    text(
                        "INSERT INTO public.tb_consent (user_id, purpose, granted, version) "
                        "VALUES (:u, :p, true, :v)"
                    ),
                    {"u": user_id, "p": purpose, "v": outbound.CONSENT_VERSION},
                )
        return SimpleNamespace(
            token=token,
            headers={"Authorization": f"Bearer {token}"},
            user_id=user_id,
            home_id=home_id,
        )

    yield make
    async with SessionLocal() as s, s.begin():
        for h in homes:
            await s.execute(text("DELETE FROM public.tb_home WHERE id = :h"), {"h": h})
