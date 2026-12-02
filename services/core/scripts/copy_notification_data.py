"""Copy the monolith's notification data into the notification database (M2.2a), idempotently.

tb_user_preference -> tb_preference; tb_notification_log -> tb_notification (SENT, email,
target 'user:<id>'). Uses DATABASE_URL and NOTIFICATION_DATABASE_URL. Rows already there are kept
(ON CONFLICT DO NOTHING). Prints the source and target counts; exit 1 when they differ.

Usage: python -m scripts.copy_notification_data
"""

import asyncio
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings

PREFS = (
    "SELECT user_id, notify_anomaly, notify_tier, weekly_summary, updated_at "
    "FROM public.tb_user_preference"
)
LOG = "SELECT id, user_id, kind, ref, sent_at FROM public.tb_notification_log"
PUT_PREF = text(
    "INSERT INTO tb_preference (user_id, notify_anomaly, notify_tier, weekly_summary, updated_at) "
    "VALUES (:user_id, :notify_anomaly, :notify_tier, :weekly_summary, :updated_at) "
    "ON CONFLICT DO NOTHING"
)
PUT_LOG = text(
    "INSERT INTO tb_notification (id, kind, channel, target, user_id, ref, status, created_at, "
    "sent_at) VALUES (:id, :kind, 'email', :target, :user_id, :ref, 'SENT', "
    ":sent_at, :sent_at) ON CONFLICT DO NOTHING"
)
# How many of the source rows are now in the target, matched on the unique key.
COUNT_PREF = text("SELECT count(*) FROM tb_preference WHERE user_id = ANY(:ids)")
COUNT_LOG = text(
    "SELECT count(*) FROM tb_notification n JOIN unnest(CAST(:u AS uuid[]), CAST(:k AS text[]), "
    "CAST(:r AS text[])) AS s(u, k, r) ON n.user_id = s.u AND n.kind = s.k AND n.ref = s.r"
)


async def main() -> int:
    if not settings.notification_database_url:
        sys.exit("NOTIFICATION_DATABASE_URL is not set")
    src = create_async_engine(settings.database_url)
    dst = create_async_engine(settings.notification_database_url)
    try:
        async with src.connect() as c:
            prefs = [dict(r._mapping) for r in await c.execute(text(PREFS))]
            logs = [dict(r._mapping) for r in await c.execute(text(LOG))]
        for x in logs:
            x["target"] = f"user:{x['user_id']}"
        async with dst.begin() as c:
            if prefs:
                await c.execute(PUT_PREF, prefs)
            if logs:
                await c.execute(PUT_LOG, logs)
            got_prefs = await c.scalar(COUNT_PREF, {"ids": [p["user_id"] for p in prefs]})
            got_logs = await c.scalar(
                COUNT_LOG,
                {
                    "u": [x["user_id"] for x in logs],
                    "k": [x["kind"] for x in logs],
                    "r": [x["ref"] for x in logs],
                },
            )
    finally:
        await src.dispose()
        await dst.dispose()
    print(f"tb_user_preference {len(prefs)} -> tb_preference {got_prefs}")
    print(f"tb_notification_log {len(logs)} -> tb_notification {got_logs}")
    return 0 if (len(prefs), len(logs)) == (got_prefs, got_logs) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
