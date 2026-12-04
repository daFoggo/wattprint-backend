import asyncio
import logging
import signal
import time
from collections.abc import Coroutine
from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from wattprint_common.exceptions import AppError
from wattprint_common.heartbeat import beat

from text2sql_service.agent.get_embedding_models import OpenRouterEmbedding
from text2sql_service.base_model import utcnow
from text2sql_service.database import get_async_engine, get_async_session_factory
from text2sql_service.model_registry import register_all_models
from text2sql_service.modules.text2sql.api import (
    DEFAULT_INTERVAL_SECONDS,
    TOPICS,
    IngestionJobRepository,
    IngestionService,
    QdrantRepository,
    analytics_sync,
)
from text2sql_service.settings import settings

register_all_models()

logger = logging.getLogger("text2sql.worker")

PURGE_INTERVAL_SECONDS = 3600


def parse_topic_intervals(raw: str) -> dict[str, int]:
    intervals = dict(DEFAULT_INTERVAL_SECONDS)
    for item in filter(None, (part.strip() for part in raw.split(","))):
        topic, separator, seconds = item.partition("=")
        topic = topic.strip()
        if (
            not separator
            or topic not in TOPICS
            or not seconds.strip().isdigit()
            or int(seconds) < 30
        ):
            raise ValueError(f"TEXT2SQL_TOPIC_INTERVALS không hợp lệ ở mục '{item}'.")
        intervals[topic] = int(seconds)
    return intervals


def _error_text(error: Exception) -> str:
    if isinstance(error, AppError):
        return f"{error.code}: {error.message}"
    return type(error).__name__


class IngestionWorker:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        intervals: dict[str, int] | None = None,
        concurrency: int | None = None,
    ) -> None:
        self.session_factory = session_factory
        self.intervals = intervals or parse_topic_intervals(settings.text2sql_topic_intervals)
        self.concurrency = concurrency or settings.text2sql_worker_concurrency
        self.stop_event = asyncio.Event()
        # Jobs and the analytics pull share these slots.
        self._slots = asyncio.Semaphore(self.concurrency)
        self._next_schedule = {topic: 0.0 for topic in TOPICS}
        self._next_purge = 0.0
        self._next_pull = 0.0
        self._pull: asyncio.Task | None = None
        self._running: set[asyncio.Task] = set()

    async def run(self) -> None:
        logger.info("Worker ingestion khởi động, tối đa %d job song song.", self.concurrency)
        while not self.stop_event.is_set():
            beat()
            self._running = {task for task in self._running if not task.done()}
            try:
                await self.tick()
            except Exception:
                logger.exception("Vòng xử lý hàng đợi ingestion gặp lỗi.")
            try:
                await asyncio.wait_for(
                    self.stop_event.wait(), settings.text2sql_worker_poll_seconds
                )
            except TimeoutError:
                pass
        logger.info("Đang dừng, chờ %d job đang chạy.", len(self._running))
        pending = self._running | ({self._pull} if self._pull else set())
        await asyncio.gather(*pending, return_exceptions=True)

    async def tick(self) -> None:
        await self.schedule_due_topics()
        await self.maintain()
        self.pull_analytics()
        while len(self._running) < self.concurrency:
            claimed = await self.claim()
            if claimed is None:
                break
            self._running.add(asyncio.create_task(self._in_slot(self.execute(*claimed))))

    async def _in_slot(self, work: Coroutine[Any, Any, None]) -> None:
        async with self._slots:
            await work

    async def schedule_due_topics(self) -> None:
        now = time.monotonic()
        due = [topic for topic in TOPICS if now >= self._next_schedule[topic]]
        if not due:
            return
        async with self.session_factory() as session:
            queue = IngestionJobRepository(session)
            for topic in due:
                await queue.enqueue_scheduled(topic, self.intervals[topic])
                self._next_schedule[topic] = now + self.intervals[topic] / 2
            await session.commit()

    def pull_analytics(self) -> None:
        if not settings.energy_export_url or time.monotonic() < self._next_pull:
            return
        if self._pull is not None and not self._pull.done():
            return
        self._next_pull = time.monotonic() + settings.analytics_pull_seconds
        self._pull = asyncio.create_task(self._in_slot(self.run_pull()))

    async def run_pull(self) -> None:
        try:
            logger.info("Đã kéo bản đọc: %s", await analytics_sync.pull(self.session_factory))
        except Exception as error:
            # Energy tắt hay lỗi thì giữ bản đang có, lượt sau kéo lại.
            logger.warning("Kéo bản đọc lỗi: %s", type(error).__name__)

    async def maintain(self) -> None:
        async with self.session_factory() as session:
            queue = IngestionJobRepository(session)
            recovered = await queue.recover_stale(
                settings.text2sql_job_timeout_seconds, settings.text2sql_job_max_attempts
            )
            if recovered:
                logger.warning("Đã đưa %d job quá hạn về hàng đợi.", recovered)
            now = time.monotonic()
            if now >= self._next_purge:
                await queue.purge_finished(
                    utcnow() - timedelta(days=settings.text2sql_job_retention_days)
                )
                self._next_purge = now + PURGE_INTERVAL_SECONDS
            await session.commit()

    async def claim(self) -> tuple[UUID, UUID, str] | None:
        async with self.session_factory() as session:
            job = await IngestionJobRepository(session).claim_next()
            if job is None:
                return None
            claimed = (job.id, job.connection_id, job.topic)
            await session.commit()
            return claimed

    async def execute(self, job_id: UUID, connection_id: UUID, topic: str) -> None:
        index = QdrantRepository()
        embedding = OpenRouterEmbedding()
        started = time.monotonic()
        try:
            async with self.session_factory() as session:
                try:
                    result = await IngestionService(session, index, embedding).sync(
                        connection_id, [topic]
                    )
                finally:
                    await session.rollback()
            outcome: dict[str, object] | None = {
                "total": result.total,
                "indexed": result.indexed,
                "unchanged": result.unchanged,
                "deleted": result.deleted,
                "seconds": round(time.monotonic() - started, 3),
            }
            error: str | None = None
            logger.info("Ingest %s/%s: %s", connection_id, topic, outcome)
        except Exception as exception:
            outcome, error = None, _error_text(exception)
            logger.warning("Ingest %s/%s lỗi: %s", connection_id, topic, error)
        finally:
            await index.close()
            await embedding.close()
        await self.finish(job_id, outcome, error)

    async def finish(
        self, job_id: UUID, outcome: dict[str, object] | None, error: str | None
    ) -> None:
        async with self.session_factory() as session:
            queue = IngestionJobRepository(session)
            job = await queue.get(job_id)
            if job is None:
                return
            if outcome is not None:
                await queue.complete(job, outcome)
            else:
                await queue.fail(
                    job, error or "Lỗi không xác định.", settings.text2sql_job_max_attempts
                )
            await session.commit()


async def serve() -> None:
    worker = IngestionWorker(get_async_session_factory())
    loop = asyncio.get_running_loop()
    for signal_name in ("SIGINT", "SIGTERM"):
        # signal.signal, not loop.add_signal_handler: the latter does not exist on Windows.
        signal.signal(
            getattr(signal, signal_name),
            lambda *_: loop.call_soon_threadsafe(worker.stop_event.set),
        )
    try:
        await worker.run()
    finally:
        await get_async_engine().dispose()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    asyncio.run(serve())


if __name__ == "__main__":
    main()
