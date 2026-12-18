# Plan: away detection (T20)

Spec: [spec.md](spec.md). Base: `a488756`. Build inline, tests first. Targeted tests run in the api container. The full
suite runs in CI.

| # | Step | Files | Proving test |
|---|---|---|---|
| 1 | Write the pure `find_away`, `whole_days` and `Away`, and the loader `away_periods` / `away_hours`, then export them from `energy.api` | `energy/services/away.py`, `energy/services/__init__.py`, `energy/api.py` | `tests/test_away.py`: normal, away 2 days, always flat, night dip, new home, held value, edge trim, appliance spike, daily snapping |
| 2 | Add the route `GET /energy/away` and the `AwayPeriod` schema, then regenerate the OpenAPI exports | `energy/routes/dashboard.py`, `energy/schemas/schema_overview.py` (+ `__init__`), `docs/course/soa/api/openapi-energy.json` | `tests/test_away.py` route cases (DB: inserted readings and aggregates backfilled; 422 on a bad window; daily member gets whole days); `tests/contract/test_openapi_contract.py` |
| 3 | Make the baselines skip away periods: `excluded_hours`, `base_7d`, presence (`feature_frame`, `activity_ratio`), device anomalies, plan days (`PlanDay.away`, `progress`) | `expect/services/features.py`, `insight/services/detectors.py`, `insight/services/plans.py`, `insight/schemas/schema_plan.py` | Unit tests for `base_frame` with away days, `progress` skipping away days, and `freeze_days` marking them; the existing expect, plans and detectors tests stay green |
| 4 | Give Wappi the away periods in `compare_periods` and `explain_usage` data, and update the tool spec wording | `tools/services/tools.py`, `services/copilot/copilot_service/energy_tool_specs.json` if the descriptions live there | `test_copilot_tools.py` case: the away list appears in the data |
| 5 | Write the docs: README/system doc line, review, push, CI | `docs/system/...`, `review.md` | CI green |

Standards: `.claude/rules/` cards for data (continuous aggregates only, local-day cuts, missing minutes never
filled), tests (a test that inserts readings backfills aggregates), copilot (tools read only the asking home).

Risks:

- `feature_frame` callers in tests that stub the DB may break when it reads `reading_1h` once more. Fix them by
  patching `away_hours` the way `scenarios_between` is patched.
- Plan JSON stored before this change has no `away` key, so readers use `.get("away")`.
