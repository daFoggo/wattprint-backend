# Contract tests

The only place allowed to import both `app` (core) and `notification_service`: they check what the two services agree on.
The conftest reuses the core fixtures (`services/core/tests/conftest.py`) and also migrates the notification test database.
