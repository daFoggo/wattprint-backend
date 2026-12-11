# account service

Owns: users (`tb_users`), consent (`tb_consent`), account verification codes and step-up tokens (`tb_account_codes`), security audit rows (`tb_account_audit`), home membership and invites (`tb_home_member`, `tb_home_invite`), the Keycloak link, demo guests, and the gateway's ext_authz.

The OpenAPI document lists 31 operations excluding `/health`. Sensitive changes accept a recent `auth_time` or a single-use token exchanged for a six-digit email code. Users with TOTP re-authenticate in Keycloak. Password and email changes return HTTP 200 with `sessions_revoked`.

Routes (`/api/v1`): `/users/*` (profile, native account settings, step-up, sessions, password, email change, Google unlink, TOTP off, public password reset, deletion), `/demo/*`, `/homes/invites/accept`, `/homes/current/{invites,members,membership}`, `/internal/authz`, `/internal/homes/{id}/recipients`, `/internal/users/{id}/{recipient,membership}` (X-Service-Key), `/health`.
Emits `account.member.removed` and `account.member.changed` through the outbox (`outbox_running` in the lifespan). Reads home profiles from core (`GET /internal/homes/{id}`) and deletes accounts as a saga (`tb_deletion_saga`: energy, copilot and notification `erase`, then Keycloak; `DELETE /users/me` requires step-up and answers 204, or 202 with `saga_id` after `SAGA_WAIT_S`; `SAGA_SWEEP_S`, `SAGA_STALE_S` set the sweeper).

Its own database (`account-db`) with its own Alembic tree (`alembic/`, applied at container start). No key to `tb_home`: homes live in core. Tests use `account_test` on the test server.

Env (`account_service/settings.py`): ACCOUNT_DATABASE_URL (falls back to DATABASE_URL), RABBITMQ_URL, KEYCLOAK_ISSUER/JWKS_URL/AUDIENCE/CLIENT_IDS, DEMO_HOMES_FILE, WATTPRINT_WEB_CLIENT_SECRET, DEMO_ADMIN_CLIENT_SECRET, ACCOUNT_ADMIN_CLIENT_SECRET, SMTP_HOST/PORT/FROM/USER/PASSWORD/STARTTLS, TRUST_GATEWAY_HEADERS, GATEWAY_KEY, INTERNAL_SERVICE_KEY, CONSENT_ENFORCED, ENERGY_URL, NOTIFICATION_URL, COPILOT_URL.

Run: Dockerfile here, build context = repo root; compose service `account`.
Test: `docker compose exec -T api pytest -q services/account/tests` (uses `account_test`, migrated through `services/account/alembic.ini`; run from the `api` container).

Rule: import only `wattprint_common` and `account_service`; never `app.*`.
