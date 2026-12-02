import socket

import pytest
from sqlalchemy.exc import DBAPIError, InterfaceError, OperationalError

from app.database import get_session
from app.main import app


class _DownSession:
    def __init__(self, exc: Exception) -> None:
        self.exc = exc

    async def execute(self, *_a, **_k):
        raise self.exc


@pytest.fixture
def db_down():
    def down(exc: Exception) -> None:
        async def dep():
            yield _DownSession(exc)

        app.dependency_overrides[get_session] = dep

    yield down
    app.dependency_overrides.pop(get_session, None)


def _op() -> Exception:
    return OperationalError("SELECT 1", {}, ConnectionRefusedError("refused"))


@pytest.mark.parametrize(
    "exc",
    [
        _op(),
        InterfaceError("SELECT 1", {}, Exception("closed")),
        DBAPIError("SELECT 1", {}, Exception("gone"), connection_invalidated=True),
        TimeoutError("connect timed out"),
        ConnectionRefusedError("refused"),
        socket.gaierror("name resolution"),
    ],
)
async def test_health_503_when_db_unreachable(client, db_down, exc):
    db_down(exc)
    r = await client.get("/api/v1/health")
    assert r.status_code == 503
    assert r.json() == {"detail": "Database unavailable", "code": "database_unavailable"}
    assert r.headers["retry-after"]


async def test_health_200_when_db_reachable(client):
    assert (await client.get("/api/v1/health")).status_code == 200


async def test_other_errors_stay_500(db_down):
    from httpx import ASGITransport, AsyncClient

    db_down(DBAPIError("SELECT 1", {}, Exception("syntax"), connection_invalidated=False))
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        r = await c.get("/api/v1/health")
    assert r.status_code == 500
