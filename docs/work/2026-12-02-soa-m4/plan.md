# M4 plan
One commit per sub-step; touched test files only; full suite once at the end; R1 Opus spec-only, R2 Sonnet scoped.

| Step | Work | Proof |
|---|---|---|
| 4.1a | core module `app/modules/tools/` : move the 15 energy tools from `copilot/services/tools.py`, route `POST /internal/tools/{name}`, idempotency for writes (alembic revision if a column is needed) | tests/test_tools_internal.py: each tool same result as direct call; write replay runs once; missing key 422; viewer blocked; unknown 404 |
| 4.1b | copilot `tool_client.run_tool` over HTTP replaces local dispatch in chat.py (key `<reply_id>:<round>:<index>`); `search_documents`, `query_data` stay local; fix existing copilot tests | tests/test_copilot_tools.py, test_copilot_api.py green; 503 from energy gives tool error and chat answers |
| 4.2a | create `services/copilot/copilot_service`, move copilot module, models (knowledge, conversation, message, tool call, speech), consumers, erase route; move Suggestion*/SavingsMeasure/ScopeToken to core; tests move to services/copilot/tests | copilot tests green; check_boundaries, check_ownership not higher |
| 4.2b | Dockerfile, compose `copilot`, Envoy routes, COPILOT_URL, X-Home-Detail path, newman | compose up healthy; newman 14/14; chat SSE through gateway |
| 4.3 | scope endpoint, `wattprint_common.claims`, copilot stops writing ScopeToken, `.claude/rules/copilot.md`, docs | claims tests; query_data path test; rule card updated |
| end | full suite once, R1 (spec only), R2, review.md, memory + debt, stop for /clear | |
