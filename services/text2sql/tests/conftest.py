"""Runs only where the `text2sql` dependency group is installed: the other images do not have it."""

import importlib.util

if importlib.util.find_spec("langgraph") is None:
    collect_ignore_glob = ["test_*.py"]
else:
    from text2sql_service.settings import settings

    # No .env and no real infrastructure: a test that needs one patches the setting itself.
    settings.__init__(
        _env_file=None,
        database_url="postgresql+psycopg://x:x@127.0.0.1:9/x",
        qdrant_url="http://127.0.0.1:9",
        openrouter_api_key=None,
        text2sql_service_key=None,
        allow_insecure_dev=True,
    )
