# notification service

Owns: notification preferences, device tokens, notification list and read state, mail, mobile push (FCM HTTP v1) and Telegram sending (anomaly and tier alerts, weekly summaries, and operations messages), its own database `notification` (Alembic in `alembic/`).

The OpenAPI document lists eight public operations excluding `/health`. Routes under `/api/v1`: `/users/me/preferences`, `/notifications`, `/notifications/devices`, `/notifications/{notification_id}/read`, `/notifications/read-all`, `/notifications/test`, `/internal/*` (`X-Service-Key`: outbound log, user erase, internal preferences patch and read-all for Wappi actions), `/health`. Envoy routes the public endpoints here; the port is not published.
Consumes `energy.alert.opened`, `energy.nilm.lagging`, `energy.plan.checkin`, `copilot.feedback.negative`, `copilot.proposal.ready`, and `account.guest.expired`. It checks recipients with account and alert state or weekly totals with energy. Email requires consent. Android receives FCM HTTP v1 and shows the inbox with read state. Telegram carries messages for maintainers.

Env (`notification_service/settings.py`): NOTIFICATION_DATABASE_URL, RABBITMQ_URL, TRUST_GATEWAY_HEADERS, GATEWAY_KEY, INTERNAL_SERVICE_KEY, ACCOUNT_URL, ENERGY_URL, DASHBOARD_URL, SMTP_*, TELEGRAM_API_URL, FEEDBACK_TELEGRAM_TOKEN/CHAT, FCM_API_URL, FCM_PROJECT_ID, FCM_CREDENTIALS_FILE (falls back to GOOGLE_APPLICATION_CREDENTIALS). Production uses Application Default Credentials for Firebase project `wattprint-8de4f`.

Run: `docker compose up -d notification` (Dockerfile here, build context = repo root).
Test: `docker compose exec -T api pytest -q services/notification/tests` (needs NOTIFICATION_DATABASE_URL; uses `<db>_test`).

Rule: import only `wattprint_common` and `notification_service`; never `app.*`.
