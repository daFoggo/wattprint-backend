---
paths:
  - "services/copilot/**"
---

# Copilot (Wappi): rules an agent must not miss

Source of truth: README "Trợ lý Wappi", docs/database/design.md "Quyền và cô lập Wappi". This card is the short version.

- Tools first: every number comes from a deterministic tool; the model only plans and explains, and each tool call stores its SQL and units.
- Tools read only the asking home, whatever the model is told; text2sql gets a 5-minute scope token that copilot asks energy for (`POST /internal/tools/query_data/scope`; copilot never writes `tb_scope_token`), set as a bind parameter with `is_local = true`, and `copilot_ro` fails closed (0 rows) without it. If energy is down, `query_data` answers unavailable. `wattprint_common.claims` (HMAC signed `home_id`, `detail`, `exp` <= 300 s) replaces the token at M6.2; the agent does not verify it yet. Until M6 text2sql still reads `copilot_ro` in energy-db (temporary path).
- Personal data (phone, ID, email, card, account numbers) is replaced by a label before a question is stored or sent (`services/privacy.py`); injection is declined and harmful questions screened (`services/guard.py`). Keep both on every new path into the LLM.
- Without its key an endpoint answers 503 (`copilot_unavailable`, `weather_unavailable`), never a crash or empty data. The two voice routes answer 503 `voice_unavailable` after their checks (sign-in, consent, quota, type, size, ownership) until a new provider exists, and send nothing out.
- Record tokens and cost in `ai.ai_message.usage`; keep the prompt's start stable so it stays cacheable. Exception, with its trigger in `services/documents.py` (`shortcut:`): the embedding calls of `search_documents` (about 15 tokens a question) are not recorded yet.
