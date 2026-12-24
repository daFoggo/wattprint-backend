import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
from sqlalchemy import text


def test_the_script_stops_without_copilot_s_own_database_url(tmp_path):
    """In the api container DATABASE_URL is core's database: loading there would reach no one."""
    env = {k: v for k, v in os.environ.items() if k != "COPILOT_SERVICE_DATABASE_URL"}
    proc = subprocess.run(
        [sys.executable, "-m", "scripts.ingest_documents", str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0
    assert "set COPILOT_SERVICE_DATABASE_URL" in proc.stderr


async def test_the_script_loads_a_folder_on_its_own(tmp_path, monkeypatch):
    """No app lifespan runs before a script: it must set up the outbound ledger itself."""
    from wattprint_common import runtime

    from copilot_service.database import SessionLocal
    from copilot_service.services import documents

    path = Path(__file__).parents[1] / "scripts" / "ingest_documents.py"
    spec = importlib.util.spec_from_file_location("ingest_documents", path)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    def vectors(request):
        n = len(json.loads(request.content)["input"])
        return httpx.Response(200, json={"data": [{"embedding": [0.1] * 1024}] * n})

    real = httpx.AsyncClient
    monkeypatch.setattr(
        documents.httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(vectors), **kw),
    )
    monkeypatch.setattr(documents.settings, "openrouter_api_key", "k")
    monkeypatch.setattr(runtime, "session_factory", None)
    (tmp_path / "a.md").write_text("---\ntitle: Ingest test\ndoc_type: other\n---\nĐiều 1.\n")
    try:
        await script.main(tmp_path)
        async with SessionLocal() as s:
            stored = await s.scalar(
                text("SELECT count(*) FROM tb_document WHERE title = 'Ingest test'")
            )
        assert stored == 1
    finally:
        async with SessionLocal() as s:
            await s.execute(text("DELETE FROM tb_document WHERE title = 'Ingest test'"))
            await s.commit()
