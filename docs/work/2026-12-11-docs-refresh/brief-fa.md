# Worker FA: wattprint-fastapi docs

Read `brief-common.md` and `facts.md` in this folder first. Repo: `D:\Dev_Projects\project-wattprint\wattprint-fastapi`.

Scope (edit only these):
- `README.md`, `docs/README.md`, `docs/system/**` (architecture, auth `keycloak.md`, database `design.md`),
  `docs/business/**` (notably `01-tai-khoan-xac-thuc`, `06-thong-bao`), `services/*/README.md`.
- BA course: `docs/course/ba/**` (business flows and diagrams).
- SOA course: `docs/course/soa/README.md`, `requirement-map.md`, `demo-runbook.md`, `report/ch02..ch08`, `phu-luc.md`,
  `report/img/*` where a figure is now wrong, `docs/course/phan-cong.md` only if it states counts.

What changed (details in `facts.md`): Android app is full parity on the real API (no mock domains); notification
service adds FCM push, device tokens, a notification list with read state (8 routes); native account settings
through the Keycloak Admin API with step-up (account now 31 operations), Keycloak 26.4.7; business fixes of
2026-12-10; everything deployed to prod.

Must check in code before writing: notification events and channels (`services/notification`), account routes and
step-up (`services/account/account_service/routes`, `services/step_up` or similar), Alembic revisions added for
account codes/audit and notification tokens/list, Envoy routes for the new paths (`envoy/`), compose services (22).
Recount route tables with `uv run python docs/course/soa/api/count_openapi.py`. The Postman appendix: state the
collections as they are (count `"request"` entries); do not invent newman results.

Checks before `worker_done`: the repo verify (`uv run ruff check services libs tests && uv run ruff format --check
services libs tests && uv run python services/core/scripts/check_boundaries.py && uv run python
services/core/scripts/check_ownership.py`), and a relative-link check of the docs you touched (every relative link
and backticked repo path exists).
