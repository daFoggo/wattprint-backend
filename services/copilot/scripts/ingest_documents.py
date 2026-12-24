"""Load source files (front matter + text) into tb_document and tb_chunk.

The folder is the whole corpus: a document with the same title is replaced, and one whose title is
not in the folder any more (renamed or removed) is deleted. Embeds with OpenRouter (about a cent for
the folder). Runs in the copilot container, whose COPILOT_SERVICE_DATABASE_URL is copilot's own
database; without that variable it stops (any other database is one copilot never reads).

    docker compose exec -T copilot rm -rf /tmp/sources  # or cp nests the folder
    docker compose cp docs/eval/legal/sources copilot:/tmp/sources
    docker compose exec -T copilot python -m scripts.ingest_documents /tmp/sources
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

from sqlalchemy import delete
from wattprint_common import runtime

from copilot_service.database import SessionLocal
from copilot_service.models import Document
from copilot_service.services.documents import ingest, parse_source
from copilot_service.settings import settings


async def main(folder: Path) -> None:
    runtime.configure(settings=settings, session_factory=SessionLocal)  # outbound.record's ledger
    async with SessionLocal() as s:
        titles = []
        for path in sorted(folder.glob("*.md")):
            meta, body = parse_source(path.read_text(encoding="utf-8"))
            n = await ingest(s, meta, body)
            titles.append(meta["title"])
            print(f"{path.name}: {n} chunk(s) — {meta['title']}")
        if titles:  # an empty or wrong folder must not wipe the corpus
            gone = await s.execute(delete(Document).where(Document.title.not_in(titles)))
            print(f"removed {gone.rowcount} document(s) not in the folder")
        await s.commit()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    if "COPILOT_SERVICE_DATABASE_URL" not in os.environ:
        sys.exit("set COPILOT_SERVICE_DATABASE_URL (run this in the copilot container)")
    asyncio.run(main(ap.parse_args().folder))
