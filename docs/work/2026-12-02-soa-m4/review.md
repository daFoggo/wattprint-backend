# Review M4 (in progress)

## Debt
- 4.2a: `X-Home-Detail` carries the member's `full`/`daily`, not the home's `ai_detail`; copilot maps `full` to `COPILOT_AI_DETAIL_DEFAULT` (daily) and `hourly` to hourly. A home whose owner chose `hourly` stays `daily` in Wappi until the gateway (4.2b) sends the effective level (`ai_detail(home, member)`, computed by account/energy).
- 4.2a: `scripts/eval_wappi.py` and `scripts/wappi_eval.py` stay in core's scripts and import both `app` and `copilot_service` (listed in `check_boundaries.py` EXEMPT, `shortcut:`); rebuild them over HTTP. `eval_wappi.ask` also runs in the api container only if `copilot_service` settings point at the same database.
- 4.2a: account's erase call goes to `/internal/users/{id}/erase` on `COPILOT_URL`; its default still points at the api container (no such route there now) until 4.2b sets it.
- 4.2a: `query_data` still inserts `tb_scope_token` itself (4.3); `copilot_service/idempotency.py` is a copy of core's `app/common/erase.py` (until M5).
- 4.2a: core's daily `outbound.prune()` still prunes the shared `tb_outbound_log`; copilot's upkeep (loop every `UPKEEP_EVERY_S`, no lock) prunes speech and, with `RETENTION_TIERS`, tool calls.
- 4.2a: queue names `core.copilot.member|guest` kept in copilot (renaming would orphan the old queues).
- 4.2a: the api image's baked `pyproject.toml` (pytest `pythonpath`/`testpaths`) lacks `services/copilot` until the image is rebuilt; until then run pytest with `-o pythonpath="..."` including `services/copilot`.
