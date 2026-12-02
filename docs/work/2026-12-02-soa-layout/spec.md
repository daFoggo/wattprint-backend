# SOA layout: services/<name>/ and libs/wattprint_common

Record: user feedback 2026-12-02 ("microservice mà nhìn vẫn như monolith"). Approval: user delegated all calls ("làm đến hết, không chờ duyệt").
Lane L (touches app/core, alembic, auth paths). Base: 053158d.

## Goal
Repo layout shows separate services; one shared package; cross-service imports fail a check.

## Target tree
```
libs/wattprint_common/wattprint_common/   shared code (was app/common): exceptions, http, events, outbound, request_id, identity, base_model, base_repository
services/notification/                    notification_service/ (code), alembic/, tests/, Dockerfile, README.md, own settings
services/core/                            app/ (package name kept: no mass import rewrite), alembic/, tests/, scripts/, Dockerfile, README.md  (account, energy, copilot until M3/M4 carve out)
```
## Requirements
R1 wattprint_common never imports `app.*` or `notification_service.*`; reads no global Settings (callers pass values / configure once).
R2 notification imports only wattprint_common and itself; no `app.*`.
R3 core imports only wattprint_common and itself; no `notification_service.*` (it talks HTTP/RabbitMQ).
R4 `scripts/check_boundaries.py` enforces R1-R3 plus the existing module-api rule; verify command and CI updated.
R5 Same behaviour: touched-file tests per stage, full suite once at the end (1164 green), newman 14/14 after compose paths change.
R6 No new logic beyond moves, import rewrites, settings injection. History preserved (`git mv`).

## Areas of concern
- `app/common/http.py`, `events.py`, `outbound.py` may read `app.core.setting`: inject instead.
- Dockerfiles: build context must include libs/; uv workspace or path dependency, uv.lock regenerated (not signed lock.json: untouched).
- alembic env paths, compose volumes/--reload-dir, CI workflow paths, docs paths in README/AGENTS/target.md.
- Stash `layout-wip-2026-12-02` is NOT used.
