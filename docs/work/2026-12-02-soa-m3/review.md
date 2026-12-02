# Review M3

Base: e5a47d5. R1 snapshot: 56e4852b975139301bc4591348057cbf29c96969. Full suite before R1: 1200 passed, 4 skipped (container, 10m39s).

## R1 (Opus, spec only)
- Must: authz answered 403 `user_inactive` for a user with an open deletion saga, so 409 `account_deleting` never reached clients through Envoy. Fixed in `routes/internal.py`; test goes through `/internal/authz` (`test_deletion_saga.py`).
- Minor, fixed: duplicate `read_home` call in `recipient`; join-vs-sole-owner-delete race (advisory lock per home in `accept_invite` and `start`; no dedicated concurrency test); unused `erase_notifications`, stale shortcut comment, core `account_url` default.
- Declined to judge by R1: permanent 4xx from copilot/notification retries forever (deliberate, nothing to compensate after energy erased); demo-home owner can delete (as before).

## R2 (Sonnet, scoped): ship
Only Minor left: notification `account_url` default (fixed after R2).

## Debt (written to ../wattprint-nextjs/docs/debt.md)
Web accepts 202 from DELETE /users/me; `STALE` 15 min in core `erase.py` and the 60 s sweeper for ORPHAN/EXPIRING rows are `shortcut:`; three scripts (`eval_wappi.py`, `wappi_eval.py`, `seed_demo_plans.py`) read members by raw SQL; `consented_sql` stays in the lib for account only.
