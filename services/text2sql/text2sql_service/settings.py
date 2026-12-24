from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Asked of OpenRouter on every call: only providers that keep nothing and train on nothing.
OPENROUTER_PRIVACY = {"zdr": True, "data_collection": "deny"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # database
    database_url: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("TEXT2SQL_DATABASE_URL", "database_url")
    )
    connection_encryption_key: SecretStr | None = Field(default=None)
    # Every route needs the header X-Service-Key with this value (server-to-server callers).
    text2sql_service_key: SecretStr | None = Field(default=None)
    # Mở /internal/export của WattPrint; khác khóa ký claim.
    text2sql_export_key: SecretStr | None = Field(default=None)
    energy_export_url: str = Field(default="")
    analytics_pull_seconds: int = Field(default=300, ge=10)
    analytics_ro_password: SecretStr | None = Field(default=None)
    # Dev only: lets the API run with TEXT2SQL_SERVICE_KEY empty (no authentication at all).
    allow_insecure_dev: bool = Field(default=False)

    # AI autofill
    openrouter_api_key: SecretStr | None = Field(default=None)
    openrouter_base_url: str = Field(default="https://openrouter.ai/api/v1")
    openrouter_model: str = Field(default="deepseek/deepseek-v4.1-flash-1214")
    openrouter_fallback_model: str = Field(default="z-ai/glm-5.3-flash")
    qdrant_url: str = Field(default="http://localhost:6333")
    text2sql_collection: str = Field(default="text2sql_semantics_v2")
    # Another model or size needs a new collection name: Qdrant fixes the vector size at creation.
    text2sql_embedding_model: str = Field(default="baai/bge-m3")
    text2sql_embedding_dimensions: int = Field(default=1024)
    text2sql_worker_concurrency: int = Field(default=4, ge=1, le=32)
    text2sql_worker_poll_seconds: float = Field(default=2.0, gt=0)
    text2sql_job_max_attempts: int = Field(default=3, ge=1)
    text2sql_job_timeout_seconds: int = Field(default=900, ge=30)
    text2sql_job_retention_days: int = Field(default=7, ge=1)
    text2sql_topic_intervals: str = Field(default="")
    text2sql_query_timeout_seconds: int = Field(default=15, ge=1, le=300)
    text2sql_query_max_rows: int = Field(default=200, ge=1, le=5000)
    text2sql_agent_max_rows_to_llm: int = Field(default=50, ge=1, le=1000)
    text2sql_agent_max_steps: int = Field(default=12, ge=1, le=50)
    text2sql_timezone: str = Field(default="Asia/Ho_Chi_Minh")
    text2sql_clarification_ttl_minutes: int = Field(default=1440, ge=5, le=43200)
    text2sql_chart_types_enabled: str = Field(default="")

    @property
    def text2sql_chart_types(self) -> frozenset[str] | None:
        names = {
            name.strip() for name in self.text2sql_chart_types_enabled.split(",") if name.strip()
        }
        return frozenset(names | {"table"}) if names else None

    def require_database_url(self) -> str:
        if self.database_url is None or not self.database_url.get_secret_value().strip():
            raise RuntimeError(
                "TEXT2SQL_DATABASE_URL is required for database migrations and backend startup"
            )
        return self.database_url.get_secret_value()

    def require_connection_encryption_key(self) -> str:
        if (
            self.connection_encryption_key is None
            or not self.connection_encryption_key.get_secret_value().strip()
        ):
            raise RuntimeError("CONNECTION_ENCRYPTION_KEY is required to register source databases")
        return self.connection_encryption_key.get_secret_value()

    def require_openrouter_api_key(self) -> str:
        if (
            self.openrouter_api_key is None
            or not self.openrouter_api_key.get_secret_value().strip()
        ):
            raise RuntimeError("OPENROUTER_API_KEY is required for AI autofill")
        return self.openrouter_api_key.get_secret_value()


settings = Settings()
