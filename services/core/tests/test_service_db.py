from app.config import settings
from scripts.service_db import sessions


def _url(maker) -> str:
    return maker.kw["bind"].url.render_as_string(hide_password=False)


def test_a_service_database_url_wins_and_the_shared_one_is_the_fallback(monkeypatch):
    monkeypatch.delenv("ACCOUNT_DATABASE_URL", raising=False)
    assert _url(sessions("ACCOUNT_DATABASE_URL")) == settings.database_url
    monkeypatch.setenv("ACCOUNT_DATABASE_URL", "postgresql+asyncpg://a:b@account-db:1/account")
    assert _url(sessions("ACCOUNT_DATABASE_URL")).endswith("@account-db:1/account")
