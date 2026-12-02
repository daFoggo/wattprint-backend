"""Environment of the copilot service: only what it reads (compose sets the same names)."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Shared with core until M5 (one physical database; the Alembic tree stays in services/core).
    database_url: str = "postgresql+asyncpg://postgres:change-me@localhost:11096/wattprint"
    rabbitmq_url: str = ""  # empty = no broker: events pile up in tb_outbox, no consumers run

    # LLM through OpenRouter (OpenAI-compatible); free-form data questions via text2sql.
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "openai/gpt-6-luna"
    openrouter_embed_model: str = "baai/bge-m3"  # the 1024-d vectors stored in tb_chunk
    copilot_llm_timeout_s: float = 20.0
    # Chat providers in the order tried (openrouter only today): a down one hands over to the next.
    copilot_llm_order: str = "openrouter"
    copilot_llm_cooldown_s: float = 60.0
    copilot_guard_model: str = "meta-llama/llama-guard-4-12b"  # empty: no content guard
    text2sql_url: str = "http://host.docker.internal:11101"
    text2sql_connection_id: str = ""
    text2sql_service_key: str = ""
    # Used when the gateway sends no X-Home-Detail (fail closed): never finer than a day.
    copilot_ai_detail_default: Literal["daily", "hourly"] = "daily"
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


settings = Settings()
