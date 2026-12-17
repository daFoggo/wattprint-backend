# core service

Owns: energy (homes, energy, billing, expect, insight, nilm, ops, tools). Package `app`, migrations in `alembic/` (hand-written), helper scripts in `scripts/`. `insight` runs scheduled jobs including `plan_checkins` (`energy.plan.checkin`). `tools` serves Wappi read tools and `dry_run` previews plus idempotent writes (`create_watch`, `cancel_watch`, `start_plan`, `stop_plan`, `alert_feedback`).

Routes (`/api/v1`) come through Envoy; the port is not published. Notification is reached by HTTP and RabbitMQ only.

Env: `app/config.py` (DATABASE_URL, RABBITMQ_URL, KEYCLOAK_*, TRUST_GATEWAY_HEADERS, GATEWAY_KEY, INTERNAL_SERVICE_KEY, NOTIFICATION_URL, ...); values in `.env` / `docker-compose.yml`.

Run: `docker compose up -d api` (Dockerfile here, build context = repo root; migrations run on start with `alembic -c services/core/alembic.ini`).
Test: `docker compose exec -T api pytest -q services/core/tests` (uses `<db>_test`). Cross-service checks: `tests/contract`.
Checks: `python services/core/scripts/check_boundaries.py`, `check_ownership.py`.

Rule: import only `wattprint_common` and `app`; never `notification_service.*`.
