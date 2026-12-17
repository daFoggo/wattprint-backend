# CI Audit — Pre-Push Check (`main`)

Read-only audit of `.github/workflows/ci.yml` across `wattprint-fastapi`, `wattprint-expo`, and `wattprint-nextjs` (audited 2026-12-18).

## Local Read-Only Checks Run

- **`wattprint-fastapi`**: `uv lock --check` (pass), `ruff check services libs tests` (pass), `ruff format --check services libs tests` (pass, 816 files), `check_boundaries.py` (pass), `check_ownership.py` (pass), `contract.schema.json` matches `actions.contract_schema()` (`True`, tracked in git), all `*.sh` scripts are LF, 0 test snapshot files. Note: parallel workers currently have untracked `services/copilot/alembic/versions/20261218_4c1e8a7d2b95_ai_action.py` and `services/copilot/tests/test_migrations.py` that must be committed and linted before push.
- **`wattprint-expo`**: local `node v22.23.3` matches `.nvmrc` (`22.23.3`); local `pnpm 12.29.0` differs from `packageManager` (`pnpm@12.14.0`). `prettier --check .` (pass), `eslint . --max-warnings 0` (pass), `tsc --noEmit` (pass). All `app.json` assets/plugins and `src/uniwind-types.d.ts` are tracked; `expo-env.d.ts` and `.expo/types/router.d.ts` are gitignored. 0 snapshot files. Parallel workers currently have 4 modified files in working tree.
- **`wattprint-nextjs`**: local `pnpm 12.29.0` differs from `packageManager` (`pnpm@11.25.0`). Tracked `.agents/skills` vs `.claude/skills` (excluding `impeccable`) have 0 diffs; `apps/dashboard/i18n/routing.ts` and `apps/web/i18n/routing.ts` are byte-identical (560 bytes). 0 snapshot files. Working tree clean.

---

## 1. `wattprint-fastapi`

Workflow: `.github/workflows/ci.yml` (`push` to `main`, `pull_request`). Services: TimescaleDB (`2.31.0-pg18`, port `11096`), RabbitMQ (`4`, port `5672`), Postgres (`18-alpine`, port `5432`), Qdrant (`v1.20.1`, port `6333`).

| job | command | risk | fix |
| --- | --- | --- | --- |
| `lint` | `uv sync --frozen --only-group dev` | Uncommitted `pyproject.toml` edits without `uv lock` fail `--frozen`; `setup-uv@v5` does not pin `uv` version. | Run `uv lock --check` before push; optionally pin `version` on `astral-sh/setup-uv@v5`. |
| `lint` | `uv run ruff check services libs tests` | Zero-tolerance lint; unlike `ruff format`, `alembic/versions/**` are not excluded from `ruff check`. Uncommitted/new files (e.g. `services/copilot/alembic/versions/20261218_4c1e8a7d2b95_ai_action.py`) could fail if not checked after staging. | Run `uv run ruff check services libs tests` after all worker files are committed. |
| `lint` | `uv run ruff format --check services libs tests` | Passes locally now (816 files), but any unformatted edit or trailing edit by parallel workers fails CI. | Run `uv run ruff format --check services libs tests` before push. |
| `lint` | `uv run python services/core/scripts/check_boundaries.py` | Cross-module import added in new work fails CI. | Run locally before push (currently passes). |
| `lint` | `uv run python services/core/scripts/check_ownership.py` | Cross-service FK/SQL/import regression fails CI. | Run locally before push (currently passes). |
| `test` | `PGPASSWORD=change-me psql -h localhost -p 11096 -U postgres -c "ALTER SYSTEM SET timescaledb.enable_cagg_reorder_groupby = off" -c "SELECT pg_reload_conf()"` | Relies on `psql` being preinstalled on `ubuntu-latest` and the DB service being ready before step runs. | Keep as-is while `ubuntu-latest` ships `postgresql-client`; install `postgresql-client` if runner image drops it. |
| `test` | `sudo apt-get update && sudo apt-get install -y libgomp1` | Transient `apt` mirror failure or runner network hiccup (only needed for `lightgbm` on Linux). | Low risk; add `--no-install-recommends` or retry if flaky. |
| `test` | `uv sync --frozen` | Installs default deps + `dev` only (no `nilm`, no `text2sql`). Any new test importing `sklearn`/`torch`/`matplotlib` passes locally if `nilm` is installed but fails in CI. | Gate optional-dep tests with `pytest.importorskip(...)` or add to `--ignore`. |
| `test` | `uv run pytest -q --ignore=services/core/tests/test_nilm_heating_context.py --ignore=services/core/tests/test_nilm_heating_groups.py` | **Env/secrets**: CI omits local `.env` (`OPENROUTER_API_KEY`, `ACCOUNT_ADMIN_CLIENT_SECRET`, `KEYCLOAK_*`) and omits `ACCOUNT_DATABASE_URL` / `COPILOT_SERVICE_DATABASE_URL` (currently works via `DATABASE_URL` fallback in `AliasChoices`, port `11096` vs local default `21096`). **Generated files**: `tests/contract/test_actions_contract.py` fails if `actions.py` changes without regenerating & committing `docs/work/2026-12-17-wappi-actions/contract.schema.json`. **OS**: `test_backup_script.py` / `test_account_admin_client_script.py` run under Linux `/bin/bash` (CRLF in `.sh` would break; currently all LF). **Migrations**: `core`/`account`/`copilot`/`notification` run `alembic upgrade head` in `conftest.py` but do **not** run `alembic check` or `-m migrations` round-trips in CI. | Ensure tests never depend on `.env`; keep `contract.schema.json` regenerated and committed; keep `.sh` LF (`.gitattributes`); optionally add `alembic check` for `core`/`account`/`copilot`/`notification`. |
| `text2sql` | `uv sync --frozen --group text2sql` | Same lockfile drift risk as `lint`/`test`. | Run `uv lock --check` before push. |
| `text2sql` | `curl --retry 30 --retry-delay 1 --retry-all-errors -fsS "$QDRANT_TEST_URL/readyz"` | Qdrant slow startup beyond 30s fails the job. | Keep retry budget >= 30s; acceptable risk. |
| `text2sql` | `uv run --group text2sql alembic upgrade head && uv run --group text2sql alembic check` (in `services/text2sql`) | Model changes without a matching Alembic revision pass locally if you only run `pytest`, but fail `alembic check` in CI. | Run `alembic check` locally whenever `services/text2sql` models change. |
| `text2sql` | `uv run --group text2sql pytest -q -rs services/text2sql/tests` | Needs live `postgres:18-alpine` (`ANALYTICS_TEST_DATABASE_URL`, rewritten to `asyncpg` internally) and `qdrant`; passes locally with `.env`, CI clears `.env` in `conftest.py`. | Keep tests independent of `.env` / `OPENROUTER_API_KEY`. |

*Commitlint*: not configured in `wattprint-fastapi`.

---

## 2. `wattprint-expo`

Workflow: `.github/workflows/ci.yml` (`push`, `pull_request`). No Docker/service containers.

| job | command | risk | fix |
| --- | --- | --- | --- |
| `check` | `actions/checkout@v7`, `pnpm/action-setup@v6`, `actions/setup-node@v7` | Newer major action tags than the other two repos (`@v4`); if any tag does not exist on GitHub, the workflow fails before running steps. | Confirm `@v7`/`@v6` tags exist on GitHub (or align with `@v4` if not). |
| `check` | `pnpm install --frozen-lockfile` | Local `pnpm` is `12.29.0` while `packageManager` pins `pnpm@12.14.0` (used by `pnpm/action-setup`). Updating `pnpm-lock.yaml` with local `12.29.0` can cause `--frozen-lockfile` mismatch under `12.14.0` in CI. | Use `corepack` / `pnpm@12.14.0` when changing deps, or bump `packageManager` to match local pnpm. |
| `check` | `pnpm format:check` (`prettier --check .`) | Fails on any unformatted file; parallel workers are editing files now. | Run `pnpm format:check` after all worker edits are committed. |
| `check` | `pnpm check` → `pnpm lint` (`eslint . --max-warnings 0`) | Zero-warnings gate. `eslint.config.js` enables `projectService: true` (`@typescript-eslint/no-deprecated`) and runs **before** `expo customize tsconfig.json` creates gitignored `expo-env.d.ts`; on a clean CI checkout, any file relying on ambient declarations from `expo-env.d.ts` can trigger lint/type errors that pass locally. | Run `expo customize tsconfig.json` before `pnpm lint`, or reorder `pnpm check` to run `typecheck` (or `expo customize`) before `lint`. |
| `check` | `pnpm check` → `pnpm typecheck` (`expo customize tsconfig.json && tsc --noEmit`) | `expo customize tsconfig.json` mutates `tsconfig.json` and creates `expo-env.d.ts`, but does **not** generate gitignored `.expo/types/router.d.ts` (`experiments.typedRoutes: true`). Code relying on generated route types passes locally (where `.expo/types/` exists) and can fail or lose strict route checking in CI. | Verify `tsc --noEmit` on a clean checkout without `.expo/`; avoid relying on untracked `.expo/types/` unless generated in CI. |
| `check` | `pnpm check` → `pnpm test` (`jest --ci`) | Linux (case-sensitive paths) vs Windows (case-insensitive); `tests/guards/structure.test.ts` scans `src/` and enforces strict layout/boundary rules. Untracked/uncommitted files from parallel workers must be committed. | Ensure import casing matches filenames exactly; run `pnpm test` after committing all worker changes. |
| `check` | `npx expo-doctor` | Unpinned `npx` fetches latest `expo-doctor` from npm and calls Expo's remote SDK API — can fail on network hiccups, upstream `expo-doctor` changes, or SDK 58/RN 0.88 version-alignment checks. Locally `/android` exists (gitignored), whereas CI runs without `/android`. | Pin `expo-doctor` in `devDependencies` (run via `pnpm exec expo-doctor`) and run it once locally before pushing to catch SDK/config warnings. |

*Commitlint*: `commitlint.config.js` + `.husky/commit-msg` run locally only, not in CI.

---

## 3. `wattprint-nextjs`

Workflow: `.github/workflows/ci.yml` (`pull_request`, `push` to `main`/`master`). Env: `AUTH_PROVIDER=keycloak`, `KEYCLOAK_CLIENT_SECRET=ci-placeholder`.

| job | command | risk | fix |
| --- | --- | --- | --- |
| `check` | `diff -rq --strip-trailing-cr -x impeccable .agents/skills .claude/skills` | Fails in CI if a skill is edited in only one folder or if tracked files diverge (currently 0 diffs). | Mirror skill edits to both `.agents/skills` and `.claude/skills` and verify before push. |
| `check` | `cmp apps/dashboard/i18n/routing.ts apps/web/i18n/routing.ts` | `cmp` is **byte-exact** (no `--strip-trailing-cr`). A CRLF vs LF difference on Windows or editing only one copy passes dev but fails CI (currently byte-identical, 560 bytes). | Keep both files identical with LF endings (or switch CI to `diff -q --strip-trailing-cr`). |
| `check` | `pnpm install --frozen-lockfile` | Local `pnpm` is `12.29.0` while `packageManager` pins `pnpm@11.25.0` (used by `pnpm/action-setup@v4`). Running `pnpm install` locally with v12 risks lockfile format drift that fails `--frozen-lockfile` under v11 in CI. Also `.nvmrc` contains `22\r` (CR); `setup-node@v4` normally trims it, but worth keeping LF. | Use `corepack` / `pnpm@11.25.0` when touching deps (or update `packageManager`); strip `\r` from `.nvmrc`. |
| `check` | `pnpm turbo run lint typecheck test --affected` | **High risk (will fail when `apps/web` is affected)**: `apps/web` `typecheck` is `tsc --noEmit` (unlike `apps/dashboard`, which runs `next typegen && tsc --noEmit`). `apps/web/next-env.d.ts` is gitignored (present locally, missing on fresh CI checkout before `next build`), and `apps/web/app/[locale]/layout.tsx` imports `../landing.css` — without `next-env.d.ts`, `tsc --noEmit` fails with `TS2307` on CSS module imports. Also `eslint --max-warnings 0` fails on any warning; `--affected` on `push` to `main` only checks packages changed in the push range (unlike local `pnpm check`). | Change `apps/web/package.json` `typecheck` to `next typegen && tsc --noEmit` (matching `apps/dashboard`). |
| `check` | `pnpm turbo run build --affected` | Local `apps/dashboard/.env.local` and `apps/web/.env` are gitignored; CI sets only `AUTH_PROVIDER` and `KEYCLOAK_CLIENT_SECRET`. Current code has safe defaults for `KEYCLOAK_ISSUER`, `KEYCLOAK_CLIENT_ID`, `API_BASE_URL`, `DASHBOARD_ORIGIN`, and `NEXT_PUBLIC_APP_URL`, so build passes today, but any new required build-time env var only in `.env.local` will fail CI. | Keep build-time env vars optional/defaulted or add placeholders to `ci.yml` `env` and `turbo.json` `build.env`. |

*Commitlint*: `commitlint.config.mjs` + `.husky/commit-msg` run locally only, not in CI.

---

## Follow-up Fixes Applied (2026-12-18)

1. **`wattprint-nextjs` (`apps/web/package.json`)**: Updated `typecheck` to `next typegen && tsc --noEmit` (matching `apps/dashboard/package.json`) so `next-env.d.ts` and `.next/types/` exist before `tsc` on clean CI checkouts.
2. **`wattprint-expo` (`.github/workflows/ci.yml`)**: Added `pnpm exec expo customize tsconfig.json` after `pnpm format:check` and before `pnpm check` so gitignored `expo-env.d.ts` is generated before `eslint` (`projectService: true`) runs.
3. **`wattprint-expo` (`.github/workflows/ci.yml`)**: Pinned `npx --yes expo-doctor@1.21.9` in CI (keeps `pnpm-lock.yaml` untouched while avoiding unpinned `npx` drift).
4. **`wattprint-fastapi` (`alembic check`)**: Not added to `core`, `account`, `copilot`, or `notification`. All four services have `alembic/` folders, but `alembic check` requires a live database connection (cannot run in the DB-less `lint` job), and all four `alembic/env.py` files explicitly use hand-written revisions without `--autogenerate` (TimescaleDB hypertables, continuous aggregates, and custom roles are not represented in SQLAlchemy metadata and would produce false diffs).
5. **pnpm bumped to `12.29.0`** (`npm view pnpm version`): updated `wattprint-nextjs` (`pnpm@11.25.0` -> `pnpm@12.29.0`, `pnpm/action-setup@v4` -> `@v6`, `README.md`) and `wattprint-expo` (`pnpm@12.14.0` -> `pnpm@12.29.0`, `eas.json`, `README.md`); `wattprint-fastapi` does not use pnpm.

