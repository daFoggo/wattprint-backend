---
paths:
  - "services/text2sql/**"
---

# text2sql: rules an agent must not miss

Source of truth: services/text2sql/README.md and services/text2sql/docs/. This card is the short version.

- Source databases are queried read-only and only through `sql_guard.validate_select`; never widen what it accepts without a test proving the old rejections still hold.
- `PiiMasker` masks rows right after the SQL runs, before they reach steps, chart suggestion or any LLM input. Graph state and checkpoints keep the placeholders; only what goes back to the user is unmasked.
- Every route needs `X-Service-Key` except `GET /api/v1/health`. With a `claim`, the claim is the only identity (`user_id` in the body is ignored).
- Error messages are client-safe: no SQL, connection URI or password.
- Layers are route -> service -> repository; repositories never commit, the caller commits once. Timestamps are aware UTC.
- `text2sql_service/agent/` never imports `modules` (`check_boundaries.py`); prompts live in `agent/prompts/`.
- A new model is imported in its module's `models/__init__.py` and its package listed in `model_registry.MODEL_PACKAGES`.
- Tests use fake LLMs and SQLite (`tests/sqlite_db.py`): `uv run --group text2sql pytest services/text2sql/tests` (the group conflicts with `nilm`). `scripts/text2sql_eval` calls the real LLM and costs money: ask first.
