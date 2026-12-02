# Plan M2

Spec: spec.md. Approved by: user delegated the decisions (kickoff.md), 2026-12-02.

| Task | Files | Test that proves it | Standards |
|---|---|---|---|
| 2.1 events | app/common/events.py, app/models/events.py, alembic revision c5d1e8f3a7b4, scripts/replay_dlq.py, compose rabbitmq | tests/test_events.py (outbox rollback, drain, broker down, inbox dedupe, handler rollback, real RabbitMQ: dedupe, DLQ after 6 deliveries, replay) | migrations.md |
| 2.2a service | app/modules/notification, app/services/notification, alembic/notification, docker/notification.Dockerfile, envoy routes, scripts/copy_notification_data.py | tests/notification/test_routes.py; live through Envoy; data copy counts 5/5 and 29/29 | auth.md |
| 2.2b sender | notification services (templates, sender, weekly, consumers, clients), POST /notifications/test, /internal/outbound | tests/notification/test_sending.py, test_templates.py | - |
| 2.3 emitters | insight alerts.announce, jobs.nilm_lag, copilot rate; deleted mail.py, notify.py, mail job | tests/test_alert_events.py; live: one mail in Mailpit for an alert fired three times | data.md |
| 2.4 internal routes | auth/routes/internal.py, insight/routes/internal.py, auth outbound merge | tests/test_internal_routes.py, test_consent.py | auth.md |
