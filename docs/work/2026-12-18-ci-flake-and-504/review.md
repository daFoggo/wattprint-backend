# Review

Base `7e462ce`. Budget: R1 full, up to two scoped rounds; one round used.

## R1 (sdlc:reviewer, Opus, full), verdict ship

Counts: must=0 should=0 minor=2. Both Minor fixed after the round:

1. The comment claimed running the retention jobs made their timing irrelevant; the scheduler can still run them during the backfill. Fixed by removing the explicit `run_job` (it could also race the scheduler on the same job, a concern R1 could not rule out) and asserting the real `keep_days` keeps raw readings past the 200-day window: a future shorter policy fails the test every run instead of now and then.
2. The contract test lost its count check and never tied a code to a status. It now asserts one mapper per status and the exact code of each (401 `invalid_credentials`, 429 `gateway_busy`, 503 `gateway_unavailable`, 504 `gateway_timeout`).

Concern 2 of the spec (the stub hides the live policies from `meter`): R1 found `test_privacy_overview.py:17` still checks the real `keep_days` against the database; the new assert in this test checks it too.

## Verification

- Old test with the retention jobs run before the backfill: `assert [] == [(…, True)]`, the CI failure, reproduced.
- Fixed test: passed 10 times in a row; both touched files pass; repo verify passed (ruff, format, boundaries, ownership).
