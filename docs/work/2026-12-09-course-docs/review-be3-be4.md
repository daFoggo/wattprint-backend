# Review BE-3 / BE-4 (R1)

Result: must=1, should=1, minor=4. Items 1-4 and 6 fixed here; item 5 moved to BE-4b.

| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | must | `demo_dlq.py` lost the replayed message: the `x-death` key `core.energy.member` has no binding on `events`, so the broker dropped it, yet evidence said `dlq=0` | The demo binds the real queue to the demo-only key `demo.dlq` (`bind_demo_key`), publishes the poison through `events` with that key, `replay_dlq` sends it back through `events` to the queue, step 5 prints the rise in deliveries and says the consumer fails it again. `--cleanup` unbinds the key. Rerun on the dev stack; `evidence.md` block replaced, not duplicated. Test: `test_demo_key_is_bound_and_replay_uses_it` |
| 2 | should | `router_ingestion.py` copied the chat error map | Declares only what ingestion raises: 401 `unauthorized`, 404 `text2sql_connection_not_found`, 503 `text2sql_index_unavailable`. `openapi-text2sql.json` exported again (64 operations); text2sql tests 380 passed, 18 skipped |
| 3 | minor | `seed_alerts_demo.py` seeded open/acknowledged rows that the detectors resolve by kind | Every row is `resolved` (`STATUS`), docstring and README say why. Test updated. Purge and seed rerun on dev: purged 240, added 240, then added 0 |
| 4 | minor | `X-Total-Count` missing in OpenAPI | `responses={200: {"headers": ...}}` on `GET /alerts`; `openapi-energy.json` exported again; contract tests 23 passed with `docs/` mounted |
| 5 | minor | `check_ownership.py` list of old tables | Moved to BE-4b |
| 6 | minor | No backup step before dropping legacy tables | `docs/system/deploy.md`: `pg_dump -t` before `api` restarts (it runs alembic at start), with the `a8d3f6b1c4e7` tables and the 2026-12-03 dump `backups/20261203T191109Z/` as the existing copy |
