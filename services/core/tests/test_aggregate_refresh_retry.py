from types import SimpleNamespace

import pytest
from sqlalchemy.exc import DBAPIError

from app.modules.energy.services import aggregates


class Conn:
    def __init__(self, fail: int, sqlstate: str = "55P03"):
        self.fail, self.sqlstate, self.calls = fail, sqlstate, 0

    async def execute(self, *_a, **_k):
        self.calls += 1
        if self.calls <= self.fail:
            raise DBAPIError("CALL", {}, SimpleNamespace(sqlstate=self.sqlstate))


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def instant(_s):
        return None

    monkeypatch.setattr(aggregates.asyncio, "sleep", instant)


async def test_a_concurrent_policy_refresh_is_waited_out():
    conn = Conn(fail=2)
    await aggregates._refresh(conn, "public.reading_1m", None, None)
    assert conn.calls == 3


async def test_it_gives_up_after_the_tries_and_never_hides_other_errors():
    with pytest.raises(DBAPIError):
        await aggregates._refresh(Conn(fail=99), "v", None, None)
    other = Conn(fail=1, sqlstate="42P01")
    with pytest.raises(DBAPIError):
        await aggregates._refresh(other, "v", None, None)
    assert other.calls == 1
