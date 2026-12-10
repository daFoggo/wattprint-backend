"""Environment of the notification service: only what it reads (compose sets the same names)."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    notification_database_url: str = ""
    rabbitmq_url: str = ""
    # Behind the gateway: trust X-Account-Id headers only on a request carrying gateway_key.
    trust_gateway_headers: bool = False
    gateway_key: str = ""
    internal_service_key: str = ""  # X-Service-Key of /internal/* and of calls to account/energy
    account_url: str = "http://account:11093/api/v1"
    energy_url: str = "http://api:11093/api/v1"
    dashboard_url: str = "http://localhost:11092"  # links in mails
    smtp_host: str = "mailpit"
    smtp_port: int = 1025
    smtp_from: str = "no-reply@wattprint.local"
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = False
    telegram_api_url: str = "https://api.telegram.org"
    feedback_telegram_token: str = ""
    feedback_telegram_chat: str = ""
    fcm_api_url: str = "https://fcm.googleapis.com"
    fcm_project_id: str = ""
    # Service-account or ADC JSON path; falls back to GOOGLE_APPLICATION_CREDENTIALS.
    fcm_credentials_file: str = ""


settings = Settings()
