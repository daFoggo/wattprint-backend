"""Environment of the account service: only what it reads (compose sets the same names)."""

from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ACCOUNT_DATABASE_URL is account's own database; DATABASE_URL is what tests and tools set.
    database_url: str = Field(
        "postgresql+asyncpg://postgres:change-me@localhost:21096/wattprint",
        validation_alias=AliasChoices("ACCOUNT_DATABASE_URL", "database_url"),
    )
    rabbitmq_url: str = ""  # empty = no broker: events pile up in tb_outbox

    # Keycloak realm URL exactly as clients see it: it must equal the token's `iss` claim.
    keycloak_issuer: str = "http://localhost:21095/realms/wattprint"
    # Where this process fetches the signing keys; empty = derived from the issuer.
    keycloak_jwks_url: str = ""
    keycloak_audience: str = "wattprint-api"
    # Comma separated clients (`azp`) accepted: the mobile app and the web dashboard.
    keycloak_client_ids: str = "wattprint-mobile,wattprint-web"
    # Demo homes (wattprint_common.demo reads this file); the image needs it next to the service.
    demo_homes_file: str = str(
        Path(__file__).resolve().parents[2] / "core" / "scripts" / "demo_homes.toml"
    )
    # Demo guests (POST /demo/homes/{key}/guest): only the dashboard may ask (its client secret).
    # The service account `wattprint-demo-admin` (manage-users) makes and deletes guests and
    # accounts. Either empty = 503.
    wattprint_web_client_secret: str = ""
    demo_admin_client_secret: str = ""
    # Service account `wattprint-account-admin` (manage-users, view-users) for account settings.
    account_admin_client_secret: str = ""

    # SMTP for verification codes and security notices (same env names as notification/Keycloak).
    smtp_host: str = "mailpit"
    smtp_port: int = 1025
    smtp_from: str = "no-reply@wattprint.local"
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = False

    # Behind the gateway: trust the X-Account-Id headers only on a request carrying gateway_key.
    trust_gateway_headers: bool = False
    gateway_key: str = ""
    internal_service_key: str = ""  # X-Service-Key of /internal/* and of calls to other services
    # Wording of wattprint_common.outbound.consented_sql: consent gates mail only when on.
    consent_enforced: bool = False
    # Where services call each other (docs/system/architecture/target.md, section 4).
    energy_url: str = "http://api:11093/api/v1"
    notification_url: str = "http://notification:11093/api/v1"
    copilot_url: str = "http://copilot:11093/api/v1"
    # Account deletion saga (target.md, 7.2): how long DELETE /users/me waits before answering 202,
    # how often the sweeper runs, and how long a saga must sit untouched before it resumes it.
    saga_wait_s: float = 8.0
    saga_sweep_s: float = 60.0
    saga_stale_s: float = 120.0

    @property
    def client_id_list(self) -> list[str]:
        return [c.strip() for c in self.keycloak_client_ids.split(",") if c.strip()]

    @property
    def jwks_url(self) -> str:
        return self.keycloak_jwks_url or f"{self.keycloak_issuer}/protocol/openid-connect/certs"

    @property
    def token_url(self) -> str:
        return self.jwks_url.removesuffix("/certs") + "/token"


settings = Settings()
