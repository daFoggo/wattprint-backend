import pytest

from scripts.service_db import sessions


def test_a_script_needs_the_service_database_url_it_writes_to(monkeypatch):
    monkeypatch.delenv("ACCOUNT_DATABASE_URL", raising=False)
    with pytest.raises(SystemExit, match="ACCOUNT_DATABASE_URL"):
        sessions("ACCOUNT_DATABASE_URL")
    monkeypatch.setenv("ACCOUNT_DATABASE_URL", "postgresql+asyncpg://a:b@account-db:1/account")
    url = sessions("ACCOUNT_DATABASE_URL").kw["bind"].url
    assert (url.host, url.database) == ("account-db", "account")
