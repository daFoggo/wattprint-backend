# Review M4 (in progress)

## Debt
- 4.2b (fixed 4.2a debt): account's authz sends Wappi's effective level (`daily`|`hourly`, from energy's `ai_detail_effective` capped by the member) in `X-Home-Detail` on `/api/v1/copilot*` paths only, one energy call per copilot request, fail closed to `daily`; copilot's `COPILOT_AI_DETAIL_DEFAULT` is gone (energy owns the default). Core has no `COPILOT_URL` setting (nothing to change there).
- 4.2b: Envoy's copilot routes keep the old timeouts (chat stream idle 150 s, others 30 s); compose `api` keeps `TEXT2SQL_*`, `CONSENT_ENFORCED`, `RETENTION_TIERS` (core still reads them), OPENROUTER_* and FEEDBACK_TELEGRAM_* moved to `copilot`.
- 4.2a: `scripts/eval_wappi.py` and `scripts/wappi_eval.py` stay in core's scripts and import both `app` and `copilot_service` (listed in `check_boundaries.py` EXEMPT, `shortcut:`); rebuild them over HTTP. `eval_wappi.ask` also runs in the api container only if `copilot_service` settings point at the same database.
- 4.2a: `query_data` still inserts `tb_scope_token` itself (4.3); `copilot_service/idempotency.py` is a copy of core's `app/common/erase.py` (until M5).
- 4.2a: core's daily `outbound.prune()` still prunes the shared `tb_outbound_log`; copilot's upkeep (loop every `UPKEEP_EVERY_S`, no lock) prunes speech and, with `RETENTION_TIERS`, tool calls.
- 4.2a: queue names `core.copilot.member|guest` kept in copilot (renaming would orphan the old queues).
- 4.2a: the api image's baked `pyproject.toml` (pytest `pythonpath`/`testpaths`) lacks `services/copilot` until the image is rebuilt; until then run pytest with `-o pythonpath="..."` including `services/copilot`.

## R1 (Opus, spec+plan only; base 9662515, snapshot 5ff65ed)
Counts: must=2 should=2 minor=2. Fixed in 91f7e13:
1. Must: 30 s tool timeout vs custom watch (text2sql 120 s) + retry 409 -> duplicate watch. Writes now wait 130 s; 409 on a write = BUSY tool error.
2. Must: tests/contract/test_copilot_scope.py not updated for 4.3 (double `transport`, live call to api). Routed to core's app in process.
3. Should: unreadable energy result raised in chat. Now a tool error; contract test that both widget schemas are equal.
4. Should: .claude/sdlc.json labels and AGENTS.md edits are the user's plugin-trial config, not M4. Ruling: left uncommitted, not part of M4 commits — cost if wrong: none, the files are untouched.
5. Minor: claim `exp` type check before arithmetic, bool rejected. 6. Minor: `ms` on non-200 now measured.

## R2 (scoped, base 5ff65ed): ship
All five fixes addressed, no new breakage; must=0 should=0 minor=0.

## Done
Full suite 1251 passed, 4 skipped (10 min); ruff, check_boundaries, check_ownership green (sql baseline lowered 2 -> 1). 4.3: energy `POST /internal/tools/query_data/scope`, copilot no longer writes tb_scope_token, `wattprint_common.claims` tested but not yet verified by the agent (M6.2), rule card updated.
