# Review M4 (in progress)

## Debt
- 4.2b (fixed 4.2a debt): account's authz sends Wappi's effective level (`daily`|`hourly`, from energy's `ai_detail_effective` capped by the member) in `X-Home-Detail` on `/api/v1/copilot*` paths only, one energy call per copilot request, fail closed to `daily`; copilot's `COPILOT_AI_DETAIL_DEFAULT` is gone (energy owns the default). Core has no `COPILOT_URL` setting (nothing to change there).
- 4.2b: Envoy's copilot routes keep the old timeouts (chat stream idle 150 s, others 30 s); compose `api` keeps `TEXT2SQL_*`, `CONSENT_ENFORCED`, `RETENTION_TIERS` (core still reads them), OPENROUTER_* and FEEDBACK_TELEGRAM_* moved to `copilot`.
- 4.2a: `scripts/eval_wappi.py` and `scripts/wappi_eval.py` stay in core's scripts and import both `app` and `copilot_service` (listed in `check_boundaries.py` EXEMPT, `shortcut:`); rebuild them over HTTP. `eval_wappi.ask` also runs in the api container only if `copilot_service` settings point at the same database.
- 4.2a: `query_data` still inserts `tb_scope_token` itself (4.3); `copilot_service/idempotency.py` is a copy of core's `app/common/erase.py` (until M5).
- 4.2a: core's daily `outbound.prune()` still prunes the shared `tb_outbound_log`; copilot's upkeep (loop every `UPKEEP_EVERY_S`, no lock) prunes speech and, with `RETENTION_TIERS`, tool calls.
- 4.2a: queue names `core.copilot.member|guest` kept in copilot (renaming would orphan the old queues).
- 4.2a: the api image's baked `pyproject.toml` (pytest `pythonpath`/`testpaths`) lacks `services/copilot` until the image is rebuilt; until then run pytest with `-o pythonpath="..."` including `services/copilot`.
