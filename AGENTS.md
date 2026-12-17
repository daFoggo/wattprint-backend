# Repository instructions

FastAPI + TimescaleDB backend of WattPrint (NILM, billing, insight, copilot, text2sql). This repo follows the sdlc process:
invoke the `sdlc` skill at the start of any code change (config: `.claude/sdlc.json`, review policy: `REVIEW.md`,
path-scoped rules: `.claude/rules/`).

## Commands

| What | Command | Healthy output |
|---|---|---|
| Verify (runs on every stop) | see `verify` in `.claude/sdlc.json`: ruff check + format check on `services libs tests`, `services/core/scripts/check_boundaries.py`, `services/core/scripts/check_ownership.py` | `All checks passed!`, `... files already formatted`, `module boundaries ok`, `ownership ok` |
| Tests (run before saying done; not in verify, too slow for the Stop hook) | `docker compose exec -T api pytest -q --ignore=services/core/tests/test_nilm_heating_context.py --ignore=services/core/tests/test_nilm_heating_groups.py` (uses `<db>_test`, `account_test`, `copilot_test` on the test server, never the dev data); while iterating, pass the touched test files | `1281 passed, 4 skipped, 26 deselected` on 2026-12-04 (about 11 min; the shared disk varies). Count without running: `pytest --collect-only -q \| tail -3` |
| text2sql tests (not in the run above) | `uv run --group text2sql pytest services/text2sql/tests`; the group conflicts with `nilm`, so it replaces the local venv until the next `uv sync` | passed; Qdrant and read-copy tests skip without `QDRANT_TEST_URL`, `ANALYTICS_TEST_DATABASE_URL` |
| Format a file you changed | `uv run ruff format <file>` | `1 file reformatted` or `left unchanged` |
| Regenerate the OpenAPI exports after changing a route or a response schema (`tests/contract/test_openapi_contract.py` fails in CI otherwise) | `uv run python services/core/scripts/export_openapi.py` | `<service> N operations` per service, then commit `docs/course/soa/api/openapi-*.json` |
| Regenerate the Wappi action contract snapshot after changing `libs/wattprint_common/wattprint_common/actions.py` (`tests/contract/test_actions_contract.py` fails in CI otherwise) | `uv run python -m wattprint_common.actions docs/work/2026-12-17-wappi-actions/contract.schema.json` | updated `contract.schema.json`, then copy it to Expo and Next |

`services/core/alembic/versions/**` is excluded from the formatter (`force-exclude`): never reformat applied migrations. The
stack must already be running (`docker compose up -d`, compose project `btl-wattprint`, set by `name:` in `docker-compose.yml`); verify execs
into it and never restarts it.

Run one pytest process at a time per test PostgreSQL instance. Pytest migrates the test database
during startup, and fresh migrations can change cluster-wide roles. For parallel suites, give each
process its own test PostgreSQL instance and point `TEST_DATABASE_URL` at a disposable database in it.

The two ignored modules import `services/core/scripts/nilm_heating_*.py`, which need `sklearn`; the api image has none, so a plain `pytest -q` stops at collection with 2 errors.

Not in verify: the NILM test that needs torch (skipped in the api image; run it in the nilm container) and the
`audit` marked database audits (`-m audit`, audit server only), and the `migrations` marked downgrade/upgrade round trips (`-m migrations`; run them when you add or change a revision). CI (`.github/workflows/ci.yml`) runs the verify checks and, in a second job, the full pytest run against a TimescaleDB service container (green on 2026-12-18, run `50173420198`); a third job, `text2sql`, runs the text2sql tests against PostgreSQL 18 and Qdrant service containers.

## Where things are

| Topic | Doc |
|---|---|
| Services, run, layout, copilot setup | `README.md` |
| Index of all docs, architecture (containers, jobs) | `docs/README.md`, `docs/system/architecture/README.md` |
| Database design and operating rules | `docs/system/database/design.md` |
| Auth | `docs/system/auth/keycloak.md` |
| Plans, specs and results of each change | `docs/work/<date>-<slug>/` (lane L) |
| Project handoff and debt | [Workspace handoff](https://github.com/daFoggo/wattprint-nextjs/blob/main/docs/handoff.md), backend debt in `docs/debt.md` ([web debt](https://github.com/daFoggo/wattprint-nextjs/blob/main/docs/debt.md) is separate), and `shortcut:` comments in code |

## Commit messages

Conventional Commits: `<type>(<scope>): <description>`, a concise scope (`db`, `auth`, `billing`, `api`), an
action-oriented description with no trailing period. Types: `feat`, `fix`, `refactor`, `perf`, `test`, `docs`,
`build`, `ci`, `chore`, `revert`. Examples: `feat(db): initialize public schema modules`,
`refactor(db): split insight and ops revisions`.

## Token budget

A morning of M2 cost about 25% of a weekly quota. Rules: full suite once per milestone (touched files while iterating); one implementer brief per stage, 150 tool calls at most; review R1 on Opus, small scoped rounds on Sonnet (the sdlc hook picks); `/clear` after each milestone commit (state lives in `docs/work/`, memory and git). `.claude/sdlc.json` pins subagent models and sets build to inline.
