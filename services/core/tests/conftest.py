import asyncio
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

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
from app.modules.auth.services import token as security  # noqa: E402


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


def pytest_configure(config):
    # Round trips of applied revisions are off by default; `-m migrations` runs them.
    config.addinivalue_line("markers", "migrations: downgrade/upgrade round trip of revisions")
    if config.option.markexpr == "not audit":  # the pyproject default, no -m given
        config.option.markexpr = "not audit and not migrations"
    asyncio.run(_ensure_test_database(settings.database_url))
    env = {k: v for k, v in os.environ.items() if not k.endswith("_DB_PASSWORD")}
    env["SEED_REFIT"] = "0"
    _migrate(["alembic", "upgrade", "head"], env)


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
def fake_jwks(monkeypatch):
    """Resolve every token's signing key to the test key instead of calling Keycloak."""
    key = SimpleNamespace(key=_KEY.public_key())
    stub = SimpleNamespace(get_signing_key_from_jwt=lambda _t: key)
    monkeypatch.setattr(security, "_jwks", stub)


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
    """What Envoy's ext_authz does: a request with a valid token of a known account goes on with the
    account's X-* headers, computed from the rows now in the database (so a test that changes a
    membership sees it on its next request). Anything else is sent as it is."""
    from app.database import SessionLocal
    from app.modules.auth.services import consent, provision_user, realm_roles
    from app.modules.auth.services.token import decode_access_token
    from app.modules.home.api import is_demo_home

    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer ") or "x-gateway-key" in request.headers:
        return
    try:  # the same checks as the service's own: a token it refuses is sent on and refused there
        claims = decode_access_token(auth[7:])
    except Exception:
        return
    async with SessionLocal() as s:
        try:  # ext_authz provisions the account on first sight
            await provision_user(s, claims)
        except Exception:  # an unusable token: the route answers it
            await s.rollback()
            return
        row = (
            await s.execute(
                text(
                    "SELECT u.id, m.home_id, m.role, m.detail FROM public.tb_users u "
                    "LEFT JOIN public.tb_home_member m ON m.user_id = u.id "
                    "WHERE u.keycloak_sub = :sub"
                ),
                {"sub": claims["sub"]},
            )
        ).first()
        if row is None:
            return
        granted = [c.purpose for c in await consent.consents(s, row.id) if c.granted]
        demo = row.home_id is not None and await is_demo_home(s, row.home_id)
    none = "none"
    del request.headers["authorization"]
    request.headers.update(
        {
            "x-gateway-key": settings.gateway_key,
            "x-account-id": str(row.id),
            "x-home-id": str(row.home_id) if row.home_id else none,
            "x-home-role": row.role or none,
            "x-home-detail": row.detail or none,
            "x-home-demo": "true" if demo else "false",
            "x-home-owner": "true" if row.role == "owner" else "false",
            "x-consents": ",".join(granted) or none,
            "x-user-roles": ",".join(realm_roles(claims)) or none,
        }
    )


@pytest.fixture(autouse=True)
def gateway_trusted(monkeypatch):
    """Core reads who calls from the gateway's headers only (home/dependencies.py)."""
    monkeypatch.setattr(settings, "trust_gateway_headers", True)
    monkeypatch.setattr(settings, "gateway_key", "gw-test-key")


@pytest.fixture(autouse=True)
def account_in_process(monkeypatch):
    """Core's calls to the account and energy services land on this app, not on 'api'."""
    from app.common import membership
    from app.modules.auth.services import clients

    monkeypatch.setattr(settings, "internal_service_key", "svc-key")
    monkeypatch.setattr(membership, "transport", ASGITransport(app=app))
    monkeypatch.setattr(clients, "_energy_transport", ASGITransport(app=app))
    membership.reset()
    yield
    membership.reset()


@pytest.fixture
def deliver_events():
    """The broker's job: hand the pending account.member.* outbox rows to core's two consumers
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
            for name, handler in (
                (consumers.ENERGY, consumers.energy_member),
                (consumers.COPILOT, consumers.copilot_member),
            ):
                await events.handle_message(
                    SessionLocal, name, uuid.UUID(body["event_id"]), body, handler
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
async def make_member(client, make_token):
    """Factory: a signed-in user who is `role` of a home (a new one, or `home_id`); cleaned up."""
    from app.database import SessionLocal

    homes: list = []

    async def make(role: str = "owner", home_id=None, consent=("wappi", "voice"), **home_cols):
        token = make_token(sub=str(uuid.uuid4()))
        me = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        async with SessionLocal() as s, s.begin():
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
                {"h": home_id, "u": me.json()["id"], "r": role},
            )
            from wattprint_common import outbound  # here: importing it at the top binds the dev DB

            for purpose in consent:  # agreed, so tests of other behaviour reach the assistant
                await s.execute(
                    text(
                        "INSERT INTO public.tb_consent (user_id, purpose, granted, version) "
                        "VALUES (:u, :p, true, :v)"
                    ),
                    {"u": me.json()["id"], "p": purpose, "v": outbound.CONSENT_VERSION},
                )
        return SimpleNamespace(
            token=token,
            headers={"Authorization": f"Bearer {token}"},
            user_id=uuid.UUID(me.json()["id"]),
            home_id=home_id,
        )

    yield make
    async with SessionLocal() as s, s.begin():
        for h in homes:
            await s.execute(text("DELETE FROM public.tb_home WHERE id = :h"), {"h": h})


@pytest.fixture(autouse=True)  # CI has no notification service: default is 'up'
def notification_erase(monkeypatch):
    """The notification service's erase route (MockTransport): records calls; `down` fails them."""
    import httpx

    from app.modules.auth.services import clients

    class Fake:
        down = False
        seen: list[httpx.Request] = []

    def handle(request):
        if Fake.down:
            raise httpx.ConnectError("down")
        Fake.seen.append(request)
        if request.method == "GET":  # /internal/outbound: no rows
            return httpx.Response(200, json=[])
        return httpx.Response(200, json={"erased": True})

    Fake.down, Fake.seen = False, []
    monkeypatch.setattr(clients, "_transport", httpx.MockTransport(handle))
    monkeypatch.setattr(clients, "_made", {})
    monkeypatch.setattr(settings, "internal_service_key", "svc-key")
    return Fake
