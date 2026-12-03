# M5 review

Base: `b0546ad`. Snapshot: `28a7013383838d1e494151218708f23aa0bacc16`. Reviewed HEAD: `c2c46d2`.

## R1 (full, sdlc:reviewer): plan steps 1-2 only

Verdict: **ship**. Counts: must=0 should=0 minor=0.

Rerun after the review (the reviewer could not run them): core `test_erase_internal.py` 6 passed, account
`test_deletion_saga.py` 10 passed, `test_check_ownership.py` 4 passed.

Not done: verifier, full suite, `-m migrations`. Steps 3-14 are not built and not reviewed.

## Second slice (full): plan steps 3-6

Base `c2c46d2`, HEAD `a331233`. Verdict: **ship**. Counts: must=0 should=0 minor=2, both fixed:
the core outbound test now deletes its own log rows; the copilot downgrade drops the function and schema `ai`.

Not done: verifier, full suite. Steps 7-14 are not built and not reviewed.

## Third slice: plan steps 7-14

Base `ac35660`, snapshot `c810990`. R1 (full): must=1 should=0 minor=3. R2 (scoped, since `c810990`): **ship**,
must=0 should=0 minor=0. All four fixed:

- Must: `ingest_documents.py` run in the api container wrote into core's database. It now stops without
  `COPILOT_SERVICE_DATABASE_URL` and runs in the copilot container.
- Minor: deviation from R10 recorded in `target.md`; stale comment; one engine per database; seed member test.

Ruling: spec R10 asks for a fallback to `DATABASE_URL`; scripts stop instead — after the cutover a fallback writes
into the old tables — cost if wrong: an operator must pass the URL.

Verification (2026-12-03):
- Full suite `1263 passed, 4 skipped, 24 deselected` (754 s), before the review fixes; after them the copilot,
  split_db, service_db and savings plan tests: 164 passed.
- `-m migrations`: 14 passed, 1 skipped (185 s).
- Cutover: dump `backups/wattprint-pre-m5-20261203.dump` (outside the repo), `split_db --check` then `--apply`,
  row counts equal for every table; newman 14 requests, 28 assertions, 0 failed.
- Verifier skipped: checked by hand on the running stack (demo guest, users/me, homes, conversations, outbound).
- Not checked live: an `account.member.*` event travelling from account-db through RabbitMQ to its consumers.

Debt: `docs/debt.md`, section "Tách database". Not pushed.
