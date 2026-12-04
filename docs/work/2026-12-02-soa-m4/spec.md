# M4 Copilot: spec (lane L)

Record: docs/system/architecture/target.md section 10 M4, sections 4, 7.4, 7.5. The user delegated all calls ("làm đến hết, không chờ duyệt"); this spec is its own approval.

## Goal
Copilot becomes the third service with its own code. It keeps the LLM loop, privacy and guard, conversations, documents, voice. Every number comes from energy over HTTP.

## Requirements
R1. Core (energy side) exposes `POST /internal/tools/{name}` for 15 tools: devices_breakdown, current_bill, bill_forecast, bill_history, device_forecast, explain_usage, compare_periods, weather, cohort, alerts, standby, propose_plan, create_watch, list_watches, cancel_watch. `query_data` and `search_documents` stay in copilot. Auth `X-Service-Key`; never routed by Envoy.
R2. Body `{home_id, user_id, lang, detail, read_only, question, args}`; result `{ok, ms, data, detail, tier, sources, widgets, links, sql}`. Same results as today's `run_tool` for the same input (widgets as JSON, rebuilt by copilot).
R3. Writes (`create_watch`, `cancel_watch`) require `Idempotency-Key = <reply_id>:<round>:<index>`; same key returns the stored result and runs once; missing key on a write = 422. `cancel_watch` is in WRITES (already) so a demo viewer gets the read-only error. Unknown tool 404; bad args = `ok:false` with the model-facing error (as today).
R4. Copilot calls it through `wattprint_common.http` (timeouts 1/30 s, retry 1 only with key or on GET-like reads; 503/504 become a tool error, the chat still answers). `ctx.report` progress of long tools is dropped (accepted, `shortcut:`).
R5. `services/copilot/copilot_service/` is a runnable service (main, settings, database, Dockerfile, README, tests), compose service `copilot`, Envoy routes `/api/v1/copilot/*` to it. It imports nothing from `app` (check_boundaries). Detail level comes from `X-Home-Detail`, role/consents/demo from gateway headers; it never reads `tb_home` or `tb_home_member`.
R6. `Suggestion`, `SuggestionFeedback`, `SavingsMeasure`, `ScopeToken` models move to core (energy side). `tb_document`/`tb_chunk`, conversations, messages, tool calls, speech move to copilot. Alembic stays in core until M5.1.
R7. `COPILOT_URL` points to the copilot service; account's erase call and outbound join keep working (`/internal/users/{id}/erase`, outbound route). Consumers `account.member.*` / `account.guest.expired` for conversations run in copilot.
R8. Copilot no longer writes `tb_scope_token`. Energy `POST /internal/tools/query_data/scope` (home_id, detail) creates the 5-minute token and returns it; copilot passes it to text2sql as today. A signed claim helper (`wattprint_common.claims`: HMAC with the service key, `home_id`, `detail`, `exp` <= 300 s, verify rejects bad signature/expired/over-long) exists and is tested; it is attached to text2sql calls only where the agent accepts it (M6.2 makes the agent verify it).
R9. `.claude/rules/copilot.md` updated in the 4.3 commit. Temporary path stays documented: until M6 text2sql still reads `copilot_ro` in energy-db.

## Areas of concern
- Shared DB until M5: copilot_service tables point at the same database; no new cross-service imports in code, FKs remain (ownership baseline must not rise).
- Idempotency storage: reuse `tb_idempotency` (add a result column by a core alembic revision) or a sibling table; test with `-m migrations`.
- Retry of a write after a lost response must not duplicate a watch (R3); `create_watch` dedupe unchecked, noted.
- Fail closed: if the claim/detail header is absent copilot treats detail as `daily`.
- SSE: chat stream passes through Envoy to copilot; idle timeout must cover text2sql's 120 s.
