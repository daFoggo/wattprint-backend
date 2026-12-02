# notification service

Owns: notification preferences and list, mail and Telegram sending (alert, weekly, feedback), its own database `notification` (Alembic in `alembic/`).

Routes (`/api/v1`): `/users/me/preferences`, `/notifications`, `/internal/*` (X-Service-Key), `/health`. Envoy routes them here; the port is not published.
Consumes RabbitMQ events; calls account and energy over HTTP.

Env (`notification_service/settings.py`): NOTIFICATION_DATABASE_URL, RABBITMQ_URL, TRUST_GATEWAY_HEADERS, GATEWAY_KEY, INTERNAL_SERVICE_KEY, ACCOUNT_URL, ENERGY_URL, DASHBOARD_URL, SMTP_*, TELEGRAM_API_URL, FEEDBACK_TELEGRAM_TOKEN/CHAT.

Run: `docker compose up -d notification` (Dockerfile here, build context = repo root).
Test: `docker compose exec -T api pytest -q services/notification/tests` (needs NOTIFICATION_DATABASE_URL; uses `<db>_test`).

Rule: import only `wattprint_common` and `notification_service`; never `app.*`.
