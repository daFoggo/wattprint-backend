---
paths:
  - "services/copilot/**"
---

# Copilot (Wappi): rules an agent must not miss

Source of truth: README "Trợ lý Wappi", docs/system/database/design.md "Quyền và cô lập Wappi". This card is the short version.

- Tools first: every number comes from a deterministic tool; the model only plans and explains, and each tool call stores its SQL and units.
- Tools read only the asking home, whatever the model is told. text2sql gets a claim signed with `TEXT2SQL_SERVICE_KEY` (`wattprint_common.claims`: `home_id`, `detail`, `exp` <= 300 s); it never reads energy's database: it answers from its own read copy, filled from `GET /internal/export/{dataset}` (own key check, `modules/tools/routes/export.py`). A change to a `copilot_ro` view changes `tests/contract/analytics_contract.json`, the export and the agent's view together. `tb_scope_token` stays in energy for the SQL of custom watches only.
- Personal data (phone, ID, email, card, account numbers) is replaced by a label before a question is stored or sent (`services/privacy.py`); injection is declined and harmful questions screened (`services/guard.py`). Keep both on every new path into the LLM. Exception: the spoken-reply classifier (`services/reply.py`) masks and declines injection but skips the Llama Guard screen, because its output is one label forced to a schema, never text shown to anyone.
- Without its key an endpoint answers 503 (`copilot_unavailable`, `weather_unavailable`), never a crash or empty data. The voice routes (transcribe, speak, message speech, classify-reply; OpenRouter MAI models, TTS falling back to ElevenLabs for a whole reading, `services/voice.py`; consent `wappi`, 60 calls/min per user) answer 503 `voice_unavailable` after their checks (sign-in, consent, quota, type, size, ownership) when OpenRouter has no key or fails, and send nothing out before those checks pass.
- Record tokens and cost in `ai.ai_message.usage`; keep the prompt's start stable so it stays cacheable. Exception, with its trigger in `services/documents.py` (`shortcut:`): the embedding calls of `search_documents` (about 15 tokens a question) are not recorded yet.
