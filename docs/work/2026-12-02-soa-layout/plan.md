# Plan: four stages, one implementer brief each (<=150 tool calls, touched-file tests only)
Standards: ponytail ultra; ruff; never ruff-format alembic/versions; no docker down/up without need (compose restart allowed).

1. libs/wattprint_common: `git mv app/common` -> libs/wattprint_common/wattprint_common; rewrite `app.common` imports (app, tests, scripts); inject settings; pyproject (uv workspace member or path dep), Dockerfiles copy libs. Test: tests/test_events.py test_http_client.py test_gateway.py + notification tests.
2. services/notification: move app/modules/notification, app/services/notification/main.py, alembic/notification, tests/notification, docker/notification.Dockerfile; own Settings in the service; README. Test: services/notification tests.
3. services/core: move remaining app/, alembic, tests, scripts, Dockerfile; fix compose, CI, ruff/pytest config, docs paths. Test: a handful of core tests + compose config + newman.
4. check_boundaries extension + test; update verify in .claude/sdlc.json, CI; check_ownership paths. Test: test_check_ownership + new boundary test.
Then: full suite once, R1 (opus, spec only), fixes, commit.
