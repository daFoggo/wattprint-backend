from pydantic import SecretStr

from text2sql_service.agent import get_chat_models
from text2sql_service.settings import settings


def test_chat_model_asks_for_zero_retention_and_a_fallback(monkeypatch):
    monkeypatch.setattr(settings, "openrouter_api_key", SecretStr("k"))
    monkeypatch.setattr(settings, "openrouter_fallback_model", "b")
    get_chat_models.get_chat_model.cache_clear()
    try:
        payload = get_chat_models.get_chat_model()._get_request_payload("x")
    finally:
        get_chat_models.get_chat_model.cache_clear()
    assert payload["model"] == settings.openrouter_model
    assert payload["extra_body"] == {
        "models": ["b"],
        "provider": {"zdr": True, "data_collection": "deny"},
    }
