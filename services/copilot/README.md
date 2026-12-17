# copilot service

Owns: Wappi's conversations and action proposals (`ai.ai_conversation`, `ai_message`, `ai_action`, `ai_tool_call`, `ai_speech`) and the document corpus (`tb_document`, `tb_chunk`). Keeps the LLM loop, privacy redaction and guard, Wappi in-app actions (propose, confirm, cancel, undo, `action_result` SSE, proactive proposals), voice routes (OpenRouter MAI models with an ElevenLabs TTS fallback if the primary provider cannot start, spoken-reply classification, one consent `wappi`), and the `query_data` and `search_documents` tools. Copilot prunes its outbound call log after 90 days. Energy figures and dry-run previews come from energy over HTTP (`POST /internal/tools/{name}`).

Routes (`/api/v1`): `/copilot/chat` (SSE), `/copilot/actions/{id}/{confirm,cancel,undo}`, `/copilot/actions/{id}/events` (SSE), `/copilot/conversations*`, `/copilot/messages/{id}/{feedback,speech}`, `/copilot/voice/{transcribe,speak,classify-reply}`, `/internal/outbound`, `/internal/users/{id}/erase` (`X-Service-Key`, `Idempotency-Key`), `/health`.
Identity comes only from the gateway's headers (`wattprint_common.identity`); `X-Home-Detail` is Wappi's effective level (account's authz sends `hourly` or `daily`: the home's `ai_detail`, or the system default, capped by the member's level); a missing or unknown value means `daily`. It emits `copilot.feedback.negative` and `copilot.proposal.ready` through the outbox and consumes `energy.alert.opened` (proactive proposals for money watches), `account.member.*`, and `account.guest.expired` (conversations of that member or guest go). Its upkeep loop prunes old speech, and old tool calls when `RETENTION_TIERS` is on.

Its own database (`copilot-db`) with its own Alembic tree (`alembic/`, applied at container start). No key to homes or users. Tests use `copilot_test` on the test server. `energy_tool_specs.json` is a copy of energy's tool specs; `tests/contract/test_tool_specs.py` fails when they differ (regenerate it from `app.modules.tools.api.TOOLS`).

Env (`copilot_service/settings.py`): COPILOT_SERVICE_DATABASE_URL (falls back to DATABASE_URL), RABBITMQ_URL, OPENROUTER_*, COPILOT_LLM_*, COPILOT_GUARD_MODEL, TEXT2SQL_*, RETENTION_TIERS, TRUST_GATEWAY_HEADERS, GATEWAY_KEY, INTERNAL_SERVICE_KEY, CONSENT_ENFORCED, ENERGY_URL, NOTIFICATION_URL, ACCOUNT_URL.

Run: compose service `copilot` (`Dockerfile` here, port 11093 inside the network, Envoy routes `/api/v1/copilot/*` to it).
Test: `docker compose exec -T api pytest -q services/copilot/tests` (uses `copilot_test`, migrated through `services/copilot/alembic`).
Scripts: `scripts/ingest_documents.py` (usage in its docstring).

Rule: import only `wattprint_common` and `copilot_service`; never `app.*`.
