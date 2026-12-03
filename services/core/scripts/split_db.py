"""Copy account's and copilot's rows from the shared database into their own (M5), once.

Source: DATABASE_URL. Targets: ACCOUNT_DATABASE_URL, COPILOT_SERVICE_DATABASE_URL, both already
migrated and empty. Stop account and copilot first: what they write after the copy is not carried
over. The source is only read. Not copied: tb_outbox, and the tb_outbound_log history (it stays in
core).

Usage: python -m scripts.split_db --check | --apply   (exit 1 = refused or counts differ)
"""

import argparse
import asyncio
import io
import os
import sys

import asyncpg
from sqlalchemy.engine import make_url

from app.config import settings

# Parents before children (the keys inside each database).
ACCOUNT = tuple(
    f"public.{t}"
    for t in (
        "tb_users tb_consent tb_home_member tb_home_invite tb_deletion_saga "
        "tb_guest_provision tb_processed_message"
    ).split()
)
COPILOT = (
    "ai.ai_conversation",
    "ai.ai_message",
    "ai.ai_speech",
    "ai.ai_tool_call",
    "public.tb_document",
    "public.tb_chunk",
    "public.tb_processed_message",
    "public.tb_idempotency",
)
PENDING = (
    "SELECT count(*) FROM public.tb_outbox WHERE published_at IS NULL "
    "AND (routing_key LIKE 'account.%' OR routing_key LIKE 'copilot.%')"
)
# Rows pointing at something that is gone: no key will say so once the databases are apart.
ORPHANS = {
    f"{table}.{column}": (
        f"SELECT count(*) FROM {table} x WHERE x.{column} IS NOT NULL "
        f"AND NOT EXISTS (SELECT 1 FROM public.{parent} p WHERE p.id = x.{column})"
    )
    for table, column, parent in (
        ("public.tb_home_member", "home_id", "tb_home"),
        ("public.tb_home_invite", "home_id", "tb_home"),
        ("ai.ai_conversation", "home_id", "tb_home"),
        ("ai.ai_conversation", "user_id", "tb_users"),
    )
}
# Generated columns (tb_chunk.tsv) are computed by the target.
COLUMNS = (
    "SELECT column_name FROM information_schema.columns WHERE table_schema = $1 "
    "AND table_name = $2 AND is_generated = 'NEVER' ORDER BY ordinal_position"
)


async def _connect(url: str) -> asyncpg.Connection:
    plain = make_url(url).set(drivername="postgresql")
    return await asyncpg.connect(plain.render_as_string(hide_password=False))


async def _count(conn: asyncpg.Connection, table: str) -> int:
    return await conn.fetchval(f"SELECT count(*) FROM {table}")


async def _copy(src: asyncpg.Connection, dst: asyncpg.Connection, table: str) -> bool:
    schema, name = table.split(".")
    columns = [r[0] for r in await dst.fetch(COLUMNS, schema, name)]
    quoted = ", ".join(f'"{c}"' for c in columns)
    # shortcut: one table at a time in memory, stream through a pipe past a few hundred MB
    buffer = io.BytesIO()
    await src.copy_from_query(f"SELECT {quoted} FROM {table}", output=buffer, format="text")
    buffer.seek(0)
    await dst.copy_to_table(name, schema_name=schema, source=buffer, columns=columns, format="text")
    want, got = await _count(src, table), await _count(dst, table)
    print(f"{table}: {want} -> {got}")
    return want == got


async def split(source_url: str, account_url: str, copilot_url: str, apply: bool) -> int:
    urls = [make_url(u) for u in (source_url, account_url, copilot_url)]
    if len({(u.host, u.port, u.database) for u in urls}) != 3:
        print("refused: the source and the two targets must be three different databases")
        return 1
    src = await _connect(source_url)
    targets = []
    try:
        for url, tables in ((account_url, ACCOUNT), (copilot_url, COPILOT)):
            targets.append((await _connect(url), tables))
        # One snapshot for every table.
        async with src.transaction(isolation="repeatable_read", readonly=True):
            blocked = []
            if pending := await src.fetchval(PENDING):
                blocked.append(f"{pending} account/copilot events not published yet")
            for dst, tables in targets:
                for table in tables:
                    if await _count(dst, table):
                        blocked.append(f"target {table} already has rows")
            for what, query in ORPHANS.items():
                if n := await src.fetchval(query):
                    print(f"note: {n} orphan rows in {what} (copied as they are)")
            for reason in blocked:
                print(f"refused: {reason}")
            if blocked:
                return 1
            if not apply:
                for table in ACCOUNT + COPILOT:
                    print(f"{table}: {await _count(src, table)} to copy")
                return 0
            # Both targets commit only when every count matches.
            open_ = [dst.transaction() for dst, _ in targets]
            for tx in open_:
                await tx.start()
            matched = [await _copy(src, dst, t) for dst, tables in targets for t in tables]
            for tx in open_:
                await (tx.commit() if all(matched) else tx.rollback())
            return 0 if all(matched) else 1
    finally:
        await src.close()
        for dst, _ in targets:
            await dst.close()  # an open transaction is rolled back


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="read only: what would happen")
    mode.add_argument("--apply", action="store_true", help="copy")
    args = ap.parse_args()
    targets = [os.environ.get(v) for v in ("ACCOUNT_DATABASE_URL", "COPILOT_SERVICE_DATABASE_URL")]
    if not all(targets):
        sys.exit("set ACCOUNT_DATABASE_URL and COPILOT_SERVICE_DATABASE_URL")
    return asyncio.run(split(settings.database_url, *targets, apply=args.apply))


if __name__ == "__main__":
    sys.exit(main())
