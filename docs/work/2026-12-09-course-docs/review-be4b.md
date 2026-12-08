# Review BE-4b (R1)

Result: must=1, should=2, minor=1. All four fixed.

| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | must | `test_schema_parity.py` of account and copilot compared with the copy in the energy database, which revision `c5e9a2d7f1b8` dropped | Both tests deleted: the copy is gone, so there is nothing to compare. `.claude/rules/migrations.md` says so. Also red for the same cause: `tests/contract/test_copilot_tables.py` (first test read the dropped `ai.*` tables; deleted, the FK test stays) and `test_outbound_merge.py` (stand-in `tb_users` lacked `is_active`, `created_at`; added in `services/core/tests/conftest.py`) |
| 2 | should | threats.md row 17 and design.md said the database role only INSERTs and SELECTs `tb_consent`, but `account_app` has UPDATE and DELETE | Both now say the code only appends (`consent.py` only INSERTs) and the role can still edit. No REVOKE: smaller and true |
| 3 | should | Copilot-owned checks lost with the core tests (git show a1fe0ee~1) | New `services/copilot/tests/test_tables.py` on copilot's test database: unaccented FTS, HNSW nearest, unique ord and NOT NULL embedding, document cascade, `ai_message` role CHECK, `tb_document` type CHECK |
| 4 | minor | `test_demo_dlq.py` half-tested a mock of `declare_queue` | Mock half removed; `DEMO_KEY` not in `KEYS` and `original_key` kept |

Checked 2026-12-09: account tests 151 passed; copilot tests 148 passed; tests/contract 56 passed, 4 skipped; sdlc verify green.
