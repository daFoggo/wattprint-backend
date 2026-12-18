# Review: away detection (T20)

Base: `a488756` (clean tree). Budget: R1 full (Opus) plus up to two scoped rounds.

## Live check (instead of the verifier)

- Gateway call with the seeded `refit.house2` account:
  `GET /api/v1/energy/away?since=2026-11-18T17:00:00Z&until=now` returned
  `[{"start":"2026-12-15T04:00:00Z","end":"2026-12-18T00:00:00Z","kind":"away","confidence":0.9}]`.
- A 2026-01-01 window (over 90 days) returned 422.
- The run ends at 00Z because the meter covered only 26 minutes of that hour while Docker Desktop was down. A gap
  breaks a run by design.
- Probe on every home: house 2 shows, besides December, three 1.5–2 day stretches (19–20/9, 2–4/10, 23–25/10).
  Their hourly rows are fridge-only, at 80–140 W, until a 3.8 kW load at 22:00, so they are real. The other demo
  homes show none.

## R1 (full, Opus)

Package `sdlc-review-a488756-96d5c50.md`, `Snapshot: 96d5c50`. Counts: must=1 should=2 minor=0.

| # | Finding | Fix | Test |
|---|---|---|---|
| M1 | A trip's first day was frozen before the run reached 24 h, so it was never marked away. Its idle day counted as plan saving for good. | `mark_away` sets or clears the flag on every stored day, each hourly `freeze_plans` run, from the plan's start up to `now` (`away_days`). The flag changes no number. | `test_a_trips_first_day_is_marked_once_the_trip_has_lasted_a_day` freezes 22/11 at 23/11 00:00 (19 quiet hours: not yet a trip), then a day later sees it marked. `test_an_away_day_is_marked_and_left_out_of_progress` covers the pure part. |
| S2 | No test covered the wiring of `excluded_hours` and `_device_anomalies` | Tests only | `test_away_hours_are_kept_out_of_training`, `test_runs_while_the_home_was_away_do_not_become_peers` |
| S3 | In cycle mode, `compare_periods` and `explain_usage` also listed trips in the gap between the compared spans | `_away` reads once over both spans and keeps the periods that overlap either | `test_compare_periods_lists_only_trips_inside_the_compared_days` |
| Not checked, fixed at its root | Training read about 393 days, so the floor and median differed from the endpoint's window | The floor is a trailing 28-day p5 per hour. The history, median and flat share come from the 28 days before each run. | `test_a_run_is_found_the_same_whatever_span_was_read`, plus the flat-home case with one evening of use |

Declined by the reviewer as out of repo: how the web and Expo clients show `PlanDay.away`. That goes into the
contract handoff for those workers.

## R2 (scoped, Sonnet)

Package `sdlc-review-96d5c50-cf4612d.md` (since R1 snapshot `96d5c50`). M1, S2 and S3 are fixed. Verdict: ship.
Counts: must=0 should=0 minor=1.

| # | Finding | Fix | Test |
|---|---|---|---|
| m1 | An earlier long trip made the 28 days before the next trip look like a flat home, so the next trip was missed | Runs already found are left out of the flat share and of the typical-day median for later runs | `test_a_long_trip_does_not_hide_the_next_one` (16 days away, 2 home, 3 away: both found) |

The R2 reviewer did not check how pandas' time-window rolling `quantile` behaves in the api image. The test suite
runs in that image (`test_away.py`, 13 passed), and the dev-data probe there finds the same four runs as before.

Rulings: none. Debt added: none.

## Verification

| Command | Result |
|---|---|
| `pytest` on the touched files (`test_away`, `test_energy_api`, `test_savings_plans`, `test_plan_checkin`, `test_tools_plan`, `test_copilot_tools`, `test_device_anomaly`, `test_usage_anomaly`, `test_tools_internal`, `test_expect_features`, `tests/contract`) in the api container | 227 passed, 15 skipped. One failure: `test_actions_contract` cannot find `docs/work/...contract.schema.json`. The api container does not mount `docs/`, and neither the file nor `actions.py` changed. |
| `pytest test_expect_features test_expect_model test_expect_device test_expect_api` | 44 passed (7.5 min) |
| ruff check, format check, `check_boundaries`, `check_ownership` | clean |
| Full suite, CI run 50213727576 | 1 failed: `test_permissions` needs a row for each new route. Fixed by adding `/energy/away` to the matrix (code, test and `docs/eval/legal/privacy/permission-matrix-after.md`). |
| Full suite, CI run [50215371867](https://github.com/daFoggo/wattprint-backend/actions/runs/50215371867) | lint, test and text2sql green |
