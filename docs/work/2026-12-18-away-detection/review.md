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
