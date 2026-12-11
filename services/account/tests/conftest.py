import asyncio
import json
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

from account_service.settings import settings

# Account's own test database, "account_test" on the same server as core's test database. Set before
# account_service.database builds its engine; DATABASE_URL stays core's (one process runs both).
settings.database_url = (
    make_url(os.environ.get("TEST_DATABASE_URL") or settings.database_url)
    .set(database="account_test")
    .render_as_string(hide_password=False)
)

# A stand-in for energy's home table, which the energy fake below reads and writes.
_ENERGY_HOME = """
CREATE TABLE IF NOT EXISTS public.tb_home (
    id uuid PRIMARY KEY DEFAULT uuidv7(),
    name varchar(255) NOT NULL,
    home_type varchar(16),
    floor_area_m2 numeric(8,2),
    occupants smallint,
    billing_cycle_day smallint NOT NULL DEFAULT 1,
    province_code varchar(16),
    ai_detail varchar(8)
)
"""

from account_service.database import engine as _engine  # noqa: E402

assert _engine.url.database == make_url(settings.database_url).database, _engine.url
from account_service.main import app  # noqa: E402
from account_service.services import clients, consent  # noqa: E402
from account_service.services import home as homes  # noqa: E402
from account_service.services import token as security  # noqa: E402
from account_service.services.user import provision_user  # noqa: E402


async def _ensure_test_database(db_url: str) -> None:
    url = make_url(db_url)
    admin = create_async_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        async with admin.connect() as c:
            if not await c.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}
            ):
                await c.execute(text(f'CREATE DATABASE "{url.database}"'))
            await c.execute(text(f'ALTER DATABASE "{url.database}" SET synchronous_commit = off'))
    finally:
        await admin.dispose()


async def _create_energy_stand_in(db_url: str) -> None:
    engine = create_async_engine(db_url)
    async with engine.begin() as c:
        await c.execute(text(_ENERGY_HOME))
    await engine.dispose()


def pytest_configure(config):
    asyncio.run(_ensure_test_database(settings.database_url))
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=Path(__file__).resolve().parents[1],
        env=os.environ  # the test database only: never the service's real migrate URL or role
        | {"ACCOUNT_DATABASE_URL": settings.database_url}
        | {"ACCOUNT_MIGRATE_DATABASE_URL": "", "ACCOUNT_APP_PASSWORD": ""},
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"migrating the test database failed:\n{proc.stdout}\n{proc.stderr}")
    asyncio.run(_create_energy_stand_in(settings.database_url))


_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(autouse=True)
def configured_runtime(monkeypatch):
    """What main.py's lifespan does, per test."""
    from wattprint_common import runtime

    from account_service.database import SessionLocal

    monkeypatch.setattr(runtime, "settings", settings)
    monkeypatch.setattr(runtime, "session_factory", SessionLocal)


@pytest.fixture(autouse=True)
def fake_jwks(monkeypatch):
    """Resolve every token's signing key to the test key instead of calling Keycloak."""
    key = SimpleNamespace(key=_KEY.public_key())
    stub = SimpleNamespace(get_signing_key_from_jwt=lambda _t: key)
    monkeypatch.setattr(security, "_jwks", stub)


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
    from account_service.database import SessionLocal

    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer ") or "x-gateway-key" in request.headers:
        return
    try:  # the same checks as the service's own: a token it refuses is sent on and refused there
        claims = security.decode_access_token(auth[7:])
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
        demo = row.home_id is not None and await homes.is_demo_home(s, row.home_id)
    none = "none"
    # Envoy forwards Authorization (`forward: true`): keep it for `sid` and `auth_time`.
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
            "x-user-roles": ",".join(security.realm_roles(claims)) or none,
        }
    )


@pytest.fixture(autouse=True)
def gateway_trusted(monkeypatch):
    monkeypatch.setattr(settings, "trust_gateway_headers", True)
    monkeypatch.setattr(settings, "gateway_key", "gw-test-key")
    monkeypatch.setattr(settings, "internal_service_key", "svc-key")


@pytest.fixture(autouse=True)
def energy(monkeypatch):
    """Core as the account service sees it (MockTransport over a stand-in table): the home
    profile, and the temporary home erase, which deletes the home row (its members cascade).
    `down` makes the calls fail."""
    from account_service.database import SessionLocal

    class Fake:
        down = False
        status = 200  # what an erase answers: 200 done, 202 running, 4xx refusal
        seen: list[httpx.Request] = []
        keys: list[str] = []
        keep_home = False  # energy in its own database: no cascade into account's rows

    async def handle(request: httpx.Request) -> httpx.Response:
        if Fake.down:
            raise httpx.ConnectError("down")
        Fake.seen.append(request)
        parts = request.url.path.split("/")
        if parts[-1] == "outbound":  # no rows
            return httpx.Response(200, json=[])
        async with SessionLocal() as s:
            if request.method == "POST" and parts[-1] == "erase":
                body = json.loads(request.content)
                Fake.keys.append(request.headers["idempotency-key"])
                if Fake.status != 200:  # a refusal (4xx) or "still running" (202)
                    return httpx.Response(Fake.status, json={"status": "running"})
                if body["owner_alone"] and not Fake.keep_home:
                    await s.execute(
                        text("DELETE FROM public.tb_home WHERE id = :h"), {"h": body["home_id"]}
                    )
                    await s.commit()
                return httpx.Response(200, json={"status": "done"})
            row = (
                await s.execute(
                    text(
                        "SELECT id, name, home_type, floor_area_m2, occupants, billing_cycle_day, "
                        "province_code, ai_detail FROM public.tb_home WHERE id = :h"
                    ),
                    {"h": parts[-1]},
                )
            ).first()
        if row is None:
            return httpx.Response(404, json={"code": "home_not_found"})
        body = {
            k: str(v) if k in ("id", "floor_area_m2") and v else v for k, v in row._mapping.items()
        }
        body |= {"role": "viewer", "detail": "full"}
        body["ai_detail_effective"] = row.ai_detail or "daily"
        return httpx.Response(200, json=body)

    Fake.down, Fake.status, Fake.seen, Fake.keys = False, 200, [], []
    monkeypatch.setattr(clients, "_energy_transport", httpx.MockTransport(handle))
    monkeypatch.setattr(clients, "_made", {})
    return Fake


@pytest.fixture(autouse=True)  # CI has no notification service: default is 'up'
def notification_erase(monkeypatch):
    """The notification service's erase route (MockTransport): records calls; `down` fails them."""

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
    return Fake


@pytest.fixture(autouse=True)
def copilot_erase(monkeypatch):
    """The copilot erase route (MockTransport): records the calls; `down` fails them."""

    class Fake:
        down = False
        seen: list[httpx.Request] = []

    def handle(request):
        if Fake.down:
            raise httpx.ConnectError("down")
        Fake.seen.append(request)
        if request.method == "GET":  # /internal/outbound: no rows
            return httpx.Response(200, json=[])
        return httpx.Response(200, json={"status": "done"})

    Fake.down, Fake.seen = False, []
    monkeypatch.setattr(clients, "_copilot_transport", httpx.MockTransport(handle))
    return Fake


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
    from account_service.database import SessionLocal

    homes_made: list = []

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
                homes_made.append(home_id)
            await s.execute(
                text(
                    "INSERT INTO public.tb_home_member (home_id, user_id, role) VALUES (:h, :u, :r)"
                ),
                {"h": home_id, "u": me.json()["id"], "r": role},
            )
            from wattprint_common import outbound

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
        for h in homes_made:
            await s.execute(text("DELETE FROM public.tb_home WHERE id = :h"), {"h": h})


@pytest.fixture
async def seeded(tmp_path, monkeypatch, client, make_member):
    """Houses 2 and 3 (their owners are in homes) and 5 (owner never seeded); answers the owners."""
    owners = [await make_member(), await make_member()]
    emails = [
        (await client.get("/api/v1/users/me", headers=o.headers)).json()["email"] for o in owners
    ]
    toml = tmp_path / "demo_homes.toml"
    toml.write_text(
        f"""
[[home]]
house = 2
owner = {{ email = "{emails[0]}", name = "REFIT House 2" }}
devices = {{ Fridge = "Fridge-Freezer", Kettle = "Kettle", Other = "Other" }}

[[home]]
house = 3
owner = {{ email = "{emails[1]}", name = "REFIT House 3" }}
devices = {{ Kettle = "Kettle" }}

[[home]]
house = 5
key = "5-heat"
name = "REFIT House 5 heat"
owner = {{ email = "nobody.{owners[0].user_id}@wattprint.local", name = "x" }}
devices = {{ Kettle = "Kettle" }}
"""
    )
    monkeypatch.setattr(settings, "demo_homes_file", str(toml))
    return owners


@pytest.fixture
def keycloak(monkeypatch, make_token):
    """Keycloak admin API and token endpoint, recorded; `refuse_grant` fails the password grant."""
    import httpx

    from account_service.services import demo

    class Kc:
        calls: list = []
        created: list = []
        deleted: list = []
        refuse_grant = False
        down = False  # every call fails to connect
        delete_status = 204  # what Keycloak answers a delete: 404 is gone, 500 refuses
        refuse_session = None  # (status, error) for refresh and logout

    def handle(request: httpx.Request) -> httpx.Response:
        Kc.calls.append(request)
        if Kc.down:
            raise httpx.ConnectError("down")
        url = str(request.url)
        session = url.endswith("/logout") or b"grant_type=refresh_token" in request.content
        if session and Kc.refuse_session:
            status, error = Kc.refuse_session
            return httpx.Response(status, json={"error": error})
        if url.endswith("/logout"):
            return httpx.Response(204)
        if session:
            return httpx.Response(
                200,
                json={
                    "access_token": "new-access",
                    "refresh_token": "new-ref",
                    "id_token": "new-idt",
                    "expires_in": 300,
                    "refresh_expires_in": 1800,
                },
            )
        if url.endswith("/token"):
            form = dict(x.split("=", 1) for x in request.content.decode().split("&"))
            if form["grant_type"] == "client_credentials":
                return httpx.Response(200, json={"access_token": "admin-token"})
            if Kc.refuse_grant:
                return httpx.Response(401, json={"error": "invalid_grant"})
            sub, email = Kc.created[-1]
            access = make_token(sub=sub, email=email, email_verified=True, name="Khách demo")
            return httpx.Response(
                200,
                json={
                    "access_token": access,
                    "refresh_token": "ref",
                    "id_token": "idt",
                    "expires_in": 300,
                    "refresh_expires_in": 1800,
                },
            )
        if request.method == "POST" and url.endswith("/users"):
            body = json.loads(request.content)
            sub = str(uuid.uuid4())
            Kc.created.append((sub, body["email"]))
            return httpx.Response(201, headers={"Location": f"{url}/{sub}"})
        if request.method == "DELETE" and "/users/" in url:
            if Kc.delete_status in (204, 404):
                Kc.deleted.append(url.rsplit("/", 1)[-1])
            return httpx.Response(Kc.delete_status)
        if request.method == "GET" and request.url.path.endswith("/users"):  # lookup by username
            name = request.url.params["username"]
            return httpx.Response(
                200, json=[{"id": s} for s, e in Kc.created if e == name and s not in Kc.deleted]
            )
        return httpx.Response(404)

    Kc.calls, Kc.created, Kc.deleted = [], [], []
    Kc.refuse_session = None
    monkeypatch.setattr(demo, "_transport", httpx.MockTransport(handle))
    monkeypatch.setattr(settings, "wattprint_web_client_secret", "web-secret")
    monkeypatch.setattr(settings, "demo_admin_client_secret", "admin-secret")
    demo._sessions.clear()
    yield Kc
    demo._sessions.clear()


@pytest.fixture
def kc_admin(monkeypatch):
    """Keycloak Admin API for `wattprint-account-admin`, backed by MockTransport."""
    from urllib.parse import parse_qs

    from account_service.services import keycloak_admin

    class Fake:
        calls: list[httpx.Request] = []
        users: dict[str, dict] = {}
        has_password = True
        totp = False
        creds: list[dict] | None = None
        google = False
        sessions: list[dict] = []
        deleted_sessions: list[str] = []
        deleted_creds: list[str] = []
        unlinked: list[str] = []
        actions_emailed: list[tuple[str, list[str]]] = []
        password_error: tuple[str, str] | None = None
        update_user_error: tuple[int, dict] | None = None
        sessions_failures = 0
        fail_next_auth = False
        down = False
        delete_session_status = 204
        token_counter = 0

    def _user_rep(sub: str) -> dict:
        if sub not in Fake.users:
            Fake.users[sub] = {
                "id": sub,
                "username": f"{sub}@example.com",
                "email": f"{sub}@example.com",
                "emailVerified": True,
                "firstName": "Test",
                "lastName": "User",
                "attributes": {"locale": ["vi"]},
            }
        return Fake.users[sub]

    def _creds() -> list[dict]:
        if Fake.creds is not None:
            return list(Fake.creds)
        out = []
        if Fake.has_password:
            out.append({"id": "pw", "type": "password"})
        if Fake.totp:
            out.append({"id": "otp1", "type": "otp"})
        return out

    def handle(request: httpx.Request) -> httpx.Response:
        Fake.calls.append(request)
        if Fake.down:
            raise httpx.ConnectError("down")
        path = request.url.path
        if path.endswith("/token"):
            form = parse_qs(request.content.decode())
            if form.get("grant_type") == ["client_credentials"]:
                Fake.token_counter += 1
                return httpx.Response(
                    200,
                    json={
                        "access_token": f"acct-admin-token-{Fake.token_counter}",
                        "expires_in": 300,
                    },
                )
            return httpx.Response(400, json={"error": "unsupported_grant_type"})
        if Fake.fail_next_auth:
            Fake.fail_next_auth = False
            return httpx.Response(401, json={"error": "invalid_token"})
        if "/admin/realms/" not in path:
            return httpx.Response(404)
        tail = path.split("/admin/realms/wattprint/", 1)[-1]
        parts = tail.split("/")
        if parts == ["users"] and request.method == "GET":
            email = request.url.params.get("email")
            matches = [
                u
                for u in Fake.users.values()
                if email and u.get("email", "").lower() == email.lower()
            ]
            return httpx.Response(200, json=matches)
        if len(parts) == 2 and parts[0] == "users":
            sub = parts[1]
            if request.method == "GET":
                return httpx.Response(200, json=dict(_user_rep(sub)))
            if request.method == "PUT":
                if Fake.update_user_error:
                    st, body = Fake.update_user_error
                    return httpx.Response(st, json=body)
                Fake.users[sub] = json.loads(request.content)
                return httpx.Response(204)
        if len(parts) == 3 and parts[0] == "users":
            sub, leaf = parts[1], parts[2]
            if leaf == "credentials" and request.method == "GET":
                return httpx.Response(200, json=_creds())
            if leaf == "reset-password" and request.method == "PUT":
                if Fake.password_error:
                    err, desc = Fake.password_error
                    return httpx.Response(400, json={"error": err, "error_description": desc})
                return httpx.Response(204)
            if leaf == "federated-identity" and request.method == "GET":
                if Fake.google:
                    return httpx.Response(
                        200,
                        json=[
                            {
                                "identityProvider": "google",
                                "userId": "google-sub",
                                "userName": _user_rep(sub)["email"],
                            }
                        ],
                    )
                return httpx.Response(200, json=[])
            if leaf == "sessions" and request.method == "GET":
                if Fake.sessions_failures > 0:
                    Fake.sessions_failures -= 1
                    return httpx.Response(500, json={"error": "sessions_down"})
                return httpx.Response(200, json=list(Fake.sessions))
            if leaf == "execute-actions-email" and request.method == "PUT":
                Fake.actions_emailed.append((sub, json.loads(request.content)))
                return httpx.Response(204)
        if (
            len(parts) == 4
            and parts[0] == "users"
            and parts[2] == "credentials"
            and request.method == "DELETE"
        ):
            Fake.deleted_creds.append(parts[3])
            if Fake.creds is not None:
                Fake.creds = [c for c in Fake.creds if c["id"] != parts[3]]
            elif parts[3] == "otp1":
                Fake.totp = False
            return httpx.Response(204)
        if (
            len(parts) == 4
            and parts[0] == "users"
            and parts[2] == "federated-identity"
            and request.method == "DELETE"
        ):
            Fake.unlinked.append(parts[3])
            if parts[3] == "google":
                Fake.google = False
            return httpx.Response(204)
        if len(parts) == 2 and parts[0] == "sessions" and request.method == "DELETE":
            if Fake.delete_session_status in (204, 404):
                Fake.deleted_sessions.append(parts[1])
            return httpx.Response(Fake.delete_session_status)
        return httpx.Response(404)

    Fake.calls = []
    Fake.users = {}
    Fake.has_password = True
    Fake.totp = False
    Fake.creds = None
    Fake.google = False
    Fake.sessions = []
    Fake.deleted_sessions = []
    Fake.deleted_creds = []
    Fake.unlinked = []
    Fake.actions_emailed = []
    Fake.password_error = None
    Fake.update_user_error = None
    Fake.sessions_failures = 0
    Fake.fail_next_auth = False
    Fake.down = False
    Fake.delete_session_status = 204
    Fake.token_counter = 0

    monkeypatch.setattr(keycloak_admin, "_transport", httpx.MockTransport(handle))
    monkeypatch.setattr(settings, "account_admin_client_secret", "account-admin-secret")
    keycloak_admin._reset_token_cache()
    yield Fake
    keycloak_admin._reset_token_cache()


@pytest.fixture
def mailbox(monkeypatch):
    """Capture account mails without touching SMTP; `fail = True` raises MailUnavailableError."""
    from account_service.services import mail
    from account_service.utils.exceptions import MailUnavailableError

    class Box:
        sent: list[tuple[str, str, dict]] = []
        fail = False
        delay = 0.0

    async def fake_send(to: str, kind: str, lang: str, **values):
        if Box.delay:
            await asyncio.sleep(Box.delay)
        if Box.fail:
            raise MailUnavailableError()
        Box.sent.append((to, kind, values))

    Box.sent = []
    Box.fail = False
    Box.delay = 0.0
    monkeypatch.setattr(mail, "send", fake_send)
    return Box


@pytest.fixture
def step_up():
    """Insert a valid step-up token for (member, purpose) and return its X-Step-Up header dict."""
    from account_service.database import SessionLocal
    from account_service.services import step_up as step_up_svc

    async def make(member, purpose: str) -> dict[str, str]:
        async with SessionLocal() as s, s.begin():
            tok = await step_up_svc.issue_token(s, member.user_id, purpose)
        return {"X-Step-Up": tok}

    return make


async def _drop_guests():
    from account_service.database import SessionLocal

    async with SessionLocal() as s, s.begin():
        await s.execute(
            text("DELETE FROM public.tb_users WHERE email LIKE '%@guest.wattprint.local'")
        )
        await s.execute(text("DELETE FROM public.tb_guest_provision"))


@pytest.fixture
async def no_guests():
    await _drop_guests()
    yield
    await _drop_guests()
