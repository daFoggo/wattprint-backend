# Review instructions

Read by the sdlc reviewer before every review of this repo. Keep it under a page.

## What blocks a merge (Must fix)
- Behavior breaks, data leaks across homes or is lost, or a rule card in `.claude/rules/` is broken.
- Auth: an endpoint other than health, provinces, `GET /demo/homes`, `POST /demo/homes/{key}/guest` (guarded by the dashboard's client secret), `POST /demo/homes/{key}/guest/mobile` (capped), `POST /demo/guest/{refresh,logout}` (guests' refresh tokens only), and `POST /users/password-reset` (rate-limited) reachable without a token, reading another home's data, or a write to a home's shared state a demo `viewer` can reach (it must take `WritableMembership`).
- Data: an edited or reformatted applied migration, a write that bypasses `ingest_readings`, a change to
  `tb_reading` from NILM, a number computed by the LLM instead of a tool, personal data reaching storage or the LLM
  unmasked.
- Money or energy math (tariff tiers, coverage, rounding) changed without a test that pins the result.

## Should fix
- Risky logic without a test that fails when it breaks.
- A new table or view missing from the grant matrix in `services/core/tests/db/test_roles.py`.

## Do not report
- Anything ruff enforces (E, F, I, B, UP, N, formatting) or `services/core/scripts/check_boundaries.py` (module imports).
- Generated and vendored paths: `keycloak/providers/**`, `dataset/*.zip`, `dataset/training/*.zip`,
  `dataset/research_*/**` (research records), `docs/course/**`, `uv.lock`.
- Deliberate scale limits marked `shortcut:` with their trigger.

## Cap
- At most five Minor findings; summarize the rest as a count.
