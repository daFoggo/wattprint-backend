"""Environment of the copilot service: only what it reads (compose sets the same names)."""

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # COPILOT_SERVICE_DATABASE_URL is copilot's own database; DATABASE_URL is the plain fallback.
    # (COPILOT_DATABASE_URL is energy's read-only role, a different thing.)
    database_url: str = Field(
        "postgresql+asyncpg://postgres:change-me@localhost:21096/wattprint",
        validation_alias=AliasChoices("COPILOT_SERVICE_DATABASE_URL", "database_url"),
    )
    rabbitmq_url: str = ""  # empty = no broker: events pile up in tb_outbox, no consumers run

    # LLM through OpenRouter (OpenAI-compatible); free-form data questions via text2sql.
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    # Not OpenAI, Anthropic or Google: OpenRouter answers 403 "not available in your region" for
    # them from this server (seen 2026-12-25).
    openrouter_model: str = "deepseek/deepseek-v4.1-flash-1214"
    openrouter_fallback_model: str = "z-ai/glm-5.3-flash"  # when the first fails; empty: none
    openrouter_embed_model: str = "baai/bge-m3"  # the 1024-d vectors stored in tb_chunk
    # Voice through OpenRouter's /audio endpoints (measured on Vietnamese, 2026-12-09).
    openrouter_stt_model: str = "microsoft/mai-transcribe-2.5"
    openrouter_tts_model: str = "microsoft/mai-voice-2.1-flash"
    openrouter_tts_voice_vi: str = "vi-VN-Harper:MAI-Voice-2.1-Flash"
    openrouter_tts_voice_en: str = "en-US-Harper:MAI-Voice-2.1-Flash"
    # Reads the whole answer when the main voice cannot start it: MAI has one provider (Azure),
    # down for hours on 2026-12-10. MP3 like the main one, ZDR-routed, $40/1M characters.
    # Empty turns it off.
    openrouter_tts_fallback_model: str = "elevenlabs/eleven-flash-v2.5"
    openrouter_tts_fallback_voice: str = "george"  # one voice for both languages
    copilot_voice_timeout_s: float = 30.0
    copilot_llm_timeout_s: float = 20.0
    # Chat providers in the order tried (openrouter only today): a down one hands over to the next.
    copilot_llm_order: str = "openrouter"
    copilot_llm_cooldown_s: float = 60.0
    copilot_guard_model: str = "meta-llama/llama-guard-4-12b"  # empty: no content guard
    text2sql_url: str = "http://text2sql:11093"
    text2sql_connection_id: str = ""
    text2sql_service_key: str = ""
    # Old tool calls out by age (privacy spec R1.2); off like core's switch of the same name.
    retention_tiers: bool = False
    upkeep_every_s: float = 86400.0

    # Behind the gateway: trust the X-Account-Id headers only on a request carrying gateway_key.
    trust_gateway_headers: bool = False
    gateway_key: str = ""
    internal_service_key: str = ""  # X-Service-Key of /internal/* and of calls to energy
    # Wording of wattprint_common.outbound.consented_sql: Wappi and voice need consent when on.
    consent_enforced: bool = False
    # Read by wattprint_common.outbound.base_url (copilot calls only openrouter and text2sql).
    openweather_base_url: str = "https://api.openweathermap.org/data/2.5"
    telegram_api_url: str = "https://api.telegram.org"
    energy_url: str = "http://api:11093/api/v1"
    notification_url: str = "http://notification:11093/api/v1"  # preferences Wappi switches
    account_url: str = "http://account:11093/api/v1"  # membership of a proposal made unasked


settings = Settings()
