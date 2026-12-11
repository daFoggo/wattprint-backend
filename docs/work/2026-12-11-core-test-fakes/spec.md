# Spec: core test fakes match the real services

Lane M (test-only). The full suite had 4 failures, one of them red in CI since 2026-12-10.

1. The account fake for `/internal/homes/{id}/recipients` returns what the real route returns
   (`services/account/account_service/routes/internal.py`): every member of the home with an `email_consent`
   flag, not only consenting members. With `CONSENT_ENFORCED=true` the old filter dropped owners, so
   `membership.owners` was empty and owner plans answered 404.
2. `test_model_and_migration_indexes_agree` compares the core database with core's own models only. Account,
   copilot and notification models share `wattprint_common.base_model.Base` and are loaded in the same pytest
   process when the whole suite runs; their tables live in other databases.
3. A missing index on a core model still fails the test.
