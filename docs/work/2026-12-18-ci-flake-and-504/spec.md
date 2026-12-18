# CI flake in the retention tiers test, and Envoy's own 504

Lane M. Base `7e462ce` (clean tree before both changes).

## 1. Envoy's own 504 gets the API error shape (commit 57b4f40)

- Problem: every API error is `{"code", "detail"}`, but a 504 that Envoy itself returns when an upstream route times out was plain text `upstream request timeout`. Clients that read `code` got nothing.
- Change: one more `local_reply_config` mapper in `envoy/envoy.yaml` for status 504, body `{"code": "gateway_timeout", "detail": ...}`, `application/json`; the contract test expects the mappers for 401, 429, 503 and 504.
- Live check: pausing `api` made `/api/v1/health` return 504 with `code: gateway_timeout` after the route timeout.

## 2. Flaky `test_a_window_older_than_the_minutes_kept_comes_back_hourly` (uncommitted)

- Source: CI run 50213727576 attempt 1, job log: `assert [] == [(datetime(2025, 9, 24, 3, 0, tzinfo=utc), True)]` for the 450-day window.
- Root cause: the test put raw readings 450 days back. The baseline policies of the test database drop `tb_reading` after 400 days, and `apply_retention.revert` (run by an earlier test in the same file) re-creates those jobs, which the TimescaleDB scheduler starts at once in the background. When the job ran between the insert and the aggregate backfill, the old raw rows were gone and the series was empty.
- Reproduced deterministically: running every `policy_retention` job explicitly before the backfill made the old test fail with the same `[]`.
- Fix: keep the explicit run of the retention jobs (their timing can no longer change the answer); stub `meter.keep_days` with the tier values (`reading_1m` 90, `reading_1h` 400), as the sibling test `test_hours_past_400_days_come_back_daily` does, and move the old window to 200 days: past the 90 days of minutes, inside both the 400 days of raw readings and of hours.
- Requirement: the test still proves that a window past the minutes kept comes back as hour buckets flagged `coarsened`, and a recent one as minutes; it passes 10 times in a row.

## Areas of concern

- Running retention jobs with `CALL run_job` while the background scheduler may run the same job.
- The stub replaces the database's real `keep_days`, so the test no longer checks that the route reads the live policies (another test covers `keep_days` itself?).
