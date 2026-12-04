import asyncio
import unittest
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch
from uuid import UUID, uuid4

from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlite_db import SqliteDatabase

from text2sql_service.base_model import utcnow
from text2sql_service.modules.business_model import models as business_model_models  # noqa: F401
from text2sql_service.modules.data_dictionary.models import ColumnDictionary, TableDictionary
from text2sql_service.modules.database_connection.models import (
    DatabaseColumn,
    DatabaseConnection,
    DatabaseSchema,
    DatabaseTable,
)
from text2sql_service.modules.expert_rule_management.services import ExpertRuleService
from text2sql_service.modules.glossary_management.services import GlossaryService
from text2sql_service.modules.metric_management.models import Metric
from text2sql_service.modules.text2sql.models.ingestion_job import (
    EVENT,
    FAILED,
    MANUAL,
    PENDING,
    RUNNING,
    SCHEDULE,
    SUCCEEDED,
    SUPERSEDED,
    IngestionJob,
)
from text2sql_service.modules.text2sql.repositories.ingestion_job_repository import (
    IngestionJobRepository,
    retry_delay_seconds,
)
from text2sql_service.modules.text2sql.services.catalog_context import (
    load_context,
)
from text2sql_service.modules.text2sql.services.index_documents import TOPIC_BUILDERS
from text2sql_service.modules.text2sql.services.ingestion_triggers import enqueue_for_changes
from text2sql_service.modules.text2sql.utils.exceptions import Text2SqlIndexUnavailableError
from text2sql_service.modules.text2sql.utils.topics import TOPICS, validate_topics
from text2sql_service.settings import settings
from text2sql_service.worker import IngestionWorker, parse_topic_intervals


def make_database(case) -> SqliteDatabase:
    database = SqliteDatabase()
    case.addCleanup(database.dispose)
    return database


async def seed_catalog(session: AsyncSession):
    connection = DatabaseConnection(
        name=f"Weather {uuid4()}", dialect="postgresql", uri_ciphertext="x"
    )
    session.add(connection)
    await session.flush()
    schema = DatabaseSchema(connection_id=connection.id, name="public")
    session.add(schema)
    await session.flush()
    table = DatabaseTable(schema_id=schema.id, name="sales", table_type="TABLE")
    session.add(table)
    await session.flush()
    column = DatabaseColumn(
        table_id=table.id, name="region", data_type="TEXT", ordinal_position=1, is_nullable=False
    )
    metric = Metric(table_id=table.id, name="revenue", label="Doanh thu", expression="SUM(amount)")
    session.add_all([column, metric, TableDictionary(table_id=table.id, display_name="Bán hàng")])
    await session.flush()
    session.add(ColumnDictionary(column_id=column.id, display_name="Khu vực"))
    await session.flush()
    return connection, table, column, metric


class TopicDocumentTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.database = make_database(self)

    async def build(self, session: AsyncSession, connection_id):
        context = await load_context(session, connection_id)
        return {topic: await TOPIC_BUILDERS[topic](session, context) for topic in TOPICS}

    async def test_registry_orders_topics_and_rejects_unknown(self) -> None:
        self.assertEqual(TOPICS, ("table", "column", "metric", "glossary", "expert_rule"))
        self.assertEqual(validate_topics(["metric", "table"]), ("table", "metric"))
        with self.assertRaises(ValueError):
            validate_topics(["metric", "unknown"])

    async def test_only_approved_glossary_and_rules_are_indexed(self) -> None:
        async with self.database.sessions() as session:
            connection, table, column, metric = await seed_catalog(session)
            service = GlossaryService(session)
            approved = await service.create_term(
                {
                    "connection_id": connection.id,
                    "canonical_name": "Doanh số",
                    "definition": "Tổng tiền bán được",
                    "synonyms": ["sales"],
                    "links": [
                        {"kind": "table", "id": table.id},
                        {"kind": "metric", "id": metric.id},
                    ],
                }
            )
            await service.approve(approved["id"], 1)
            await service.create_term(
                {
                    "connection_id": connection.id,
                    "canonical_name": "Nháp",
                    "definition": "Chưa duyệt",
                    "synonyms": [],
                    "links": [],
                }
            )
            rules = ExpertRuleService(session)
            rule = await rules.create_rule(
                {
                    "connection_id": connection.id,
                    "table_id": table.id,
                    "name": "Miền Bắc",
                    "description": "Chỉ tính miền Bắc",
                    "conditions": [
                        {
                            "column_id": column.id,
                            "operator": "equals",
                            "value_type": "string",
                            "value": "Bắc",
                        }
                    ],
                    "exceptions": [{"when": "báo cáo quý", "outcome": "bỏ lọc"}],
                    "examples": [{"question": "doanh thu miền Bắc", "intent": "lọc theo vùng"}],
                    "glossary_term_ids": [UUID(str(approved["id"]))],
                    "metric_ids": [metric.id],
                }
            )
            await rules.approve(rule["id"], 1)
            await session.flush()
            documents = await self.build(session, connection.id)

        self.assertEqual(
            {topic: len(items) for topic, items in documents.items()},
            {
                "table": 1,
                "column": 1,
                "metric": 1,
                "glossary": 1,
                "expert_rule": 1,
            },
        )
        glossary = documents["glossary"][0]
        self.assertIn("Doanh số", glossary.text)
        self.assertIn("Tổng tiền bán được", glossary.text)
        self.assertIn("Bảng Bán hàng", glossary.text)
        self.assertIn("Metric Doanh thu", glossary.text)
        self.assertEqual(glossary.payload["metric_ids"], [str(metric.id)])
        self.assertIsNone(glossary.table_id)
        expert_rule = documents["expert_rule"][0]
        self.assertIn("Khu vực bằng Bắc", expert_rule.text)
        self.assertIn("khi báo cáo quý thì bỏ lọc", expert_rule.text)
        self.assertIn("Thuật ngữ: Doanh số", expert_rule.text)
        self.assertEqual(expert_rule.table_id, str(table.id))


class JobQueueTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.database = make_database(self)

    async def asyncSetUp(self) -> None:
        self.session = self.database.sessions()
        self.addAsyncCleanup(self.session.close)
        self.connection, *_ = await seed_catalog(self.session)
        self.queue = IngestionJobRepository(self.session)

    async def jobs(self, **filters):
        return list(await self.session.scalars(select(IngestionJob).filter_by(**filters)))

    async def test_enqueue_coalesces_pending_jobs(self) -> None:
        await self.session.execute(IngestionJob.__table__.delete())
        await self.queue.enqueue([self.connection.id], ["metric", "glossary"], MANUAL)
        await self.queue.enqueue([self.connection.id], ["metric"], EVENT)
        self.assertEqual(sorted(job.topic for job in (await self.jobs())), ["glossary", "metric"])
        self.assertEqual({job.source for job in (await self.jobs(topic="metric"))}, {MANUAL})

    async def test_claim_runs_one_job_per_key_and_allows_requeue_while_running(self) -> None:
        await self.session.execute(IngestionJob.__table__.delete())
        await self.queue.enqueue([self.connection.id], ["metric"], EVENT)
        first = await self.queue.claim_next()
        self.assertEqual((first.status, first.attempts), (RUNNING, 1))
        await self.queue.enqueue([self.connection.id], ["metric"], EVENT)
        self.assertEqual(len(await self.jobs(status=PENDING)), 1)
        self.assertIsNone(await self.queue.claim_next())
        await self.queue.complete(first, {"indexed": 1})
        second = await self.queue.claim_next()
        self.assertIsNotNone(second)
        self.assertNotEqual(second.id, first.id)
        self.assertEqual(first.status, SUCCEEDED)
        self.assertEqual(first.result, {"indexed": 1})

    async def test_claim_respects_run_after(self) -> None:
        await self.session.execute(IngestionJob.__table__.delete())
        await self.queue.enqueue([self.connection.id], ["metric"], EVENT)
        job = (await self.jobs())[0]
        job.run_after = utcnow() + timedelta(minutes=5)
        await self.session.flush()
        self.assertIsNone(await self.queue.claim_next())

    async def test_fail_retries_with_backoff_then_gives_up(self) -> None:
        await self.session.execute(IngestionJob.__table__.delete())
        await self.queue.enqueue([self.connection.id], ["metric"], EVENT)
        job = await self.queue.claim_next()
        before = utcnow()
        await self.queue.fail(job, "text2sql_index_unavailable: x", max_attempts=2)
        self.assertEqual(job.status, PENDING)
        self.assertGreaterEqual(job.run_after.replace(tzinfo=None), before.replace(tzinfo=None))
        job.run_after = utcnow() - timedelta(seconds=1)
        await self.session.flush()
        job = await self.queue.claim_next()
        self.assertEqual(job.attempts, 2)
        await self.queue.fail(job, "again", max_attempts=2)
        self.assertEqual(job.status, FAILED)
        self.assertIsNotNone(job.finished_at)
        self.assertEqual(job.last_error, "again")

    async def test_fail_marks_superseded_when_newer_pending_exists(self) -> None:
        await self.session.execute(IngestionJob.__table__.delete())
        await self.queue.enqueue([self.connection.id], ["metric"], EVENT)
        job = await self.queue.claim_next()
        await self.queue.enqueue([self.connection.id], ["metric"], EVENT)
        await self.queue.fail(job, "boom", max_attempts=3)
        self.assertEqual(job.status, SUPERSEDED)
        self.assertEqual(len(await self.jobs(status=PENDING)), 1)

    async def test_retry_delay_grows_and_is_capped(self) -> None:
        self.assertEqual([retry_delay_seconds(attempt) for attempt in (1, 2, 3)], [30, 60, 120])
        self.assertEqual(retry_delay_seconds(50), 900)

    async def test_scheduled_enqueue_skips_recently_scheduled_topics(self) -> None:
        await self.session.execute(IngestionJob.__table__.delete())
        inactive = DatabaseConnection(
            name=f"Off {uuid4()}", dialect="postgresql", uri_ciphertext="x", is_active=False
        )
        self.session.add(inactive)
        await self.session.flush()
        await self.session.execute(IngestionJob.__table__.delete())
        self.assertEqual(await self.queue.enqueue_scheduled("metric", 300), 1)
        self.assertEqual({job.connection_id for job in (await self.jobs())}, {self.connection.id})
        for job in await self.jobs():
            job.status = SUCCEEDED
        await self.session.flush()
        self.assertEqual(await self.queue.enqueue_scheduled("metric", 300), 0)
        self.assertEqual(await self.queue.enqueue_scheduled("glossary", 300), 1)
        self.assertEqual({job.source for job in (await self.jobs())}, {SCHEDULE})

    async def test_recover_stale_and_purge(self) -> None:
        await self.session.execute(IngestionJob.__table__.delete())
        await self.queue.enqueue([self.connection.id], ["metric"], EVENT)
        job = await self.queue.claim_next()
        job.started_at = utcnow() - timedelta(hours=1)
        await self.session.flush()
        self.assertEqual(await self.queue.recover_stale(timeout_seconds=900, max_attempts=3), 1)
        self.assertEqual(job.status, PENDING)
        job.status = SUCCEEDED
        job.finished_at = utcnow() - timedelta(days=10)
        await self.session.flush()
        self.assertEqual(await self.queue.purge_finished(utcnow() - timedelta(days=7)), 1)
        self.assertEqual((await self.jobs()), [])


class TriggerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.database = make_database(self)

    async def asyncSetUp(self) -> None:
        self.session = self.database.sessions()
        event.listen(self.session.sync_session, "after_flush", enqueue_for_changes)
        self.addAsyncCleanup(self.session.close)

    async def pending(self):
        return sorted(
            (str(job.connection_id), job.topic)
            for job in await self.session.scalars(
                select(IngestionJob).where(IngestionJob.status == PENDING)
            )
        )

    async def test_structure_change_queues_every_topic_once(self) -> None:
        connection, *_ = await seed_catalog(self.session)
        await self.session.commit()
        self.assertEqual(
            await self.pending(), sorted((str(connection.id), topic) for topic in TOPICS)
        )
        self.assertEqual(
            {job.source for job in await self.session.scalars(select(IngestionJob))}, {EVENT}
        )

    async def test_glossary_change_queues_only_dependent_topics(self) -> None:
        connection, table, _, metric = await seed_catalog(self.session)
        await self.session.commit()
        await self.session.execute(IngestionJob.__table__.update().values(status=SUCCEEDED))
        await self.session.commit()
        await GlossaryService(self.session).create_term(
            {
                "connection_id": connection.id,
                "canonical_name": "Doanh số",
                "definition": "Tổng tiền",
                "synonyms": [],
                "links": [],
            }
        )
        await self.session.commit()
        self.assertEqual(
            await self.pending(),
            sorted((str(connection.id), topic) for topic in ("glossary", "expert_rule")),
        )

    async def test_unmodified_and_unwatched_objects_do_not_queue(self) -> None:
        connection, table, _, metric = await seed_catalog(self.session)
        await self.session.commit()
        await self.session.execute(IngestionJob.__table__.update().values(status=SUCCEEDED))
        await self.session.commit()
        metric.label = metric.label
        connection.name = "Renamed"
        await self.session.commit()
        self.assertEqual(await self.pending(), [])

    async def test_metric_edit_and_delete_queue_metric_topics(self) -> None:
        connection, table, _, metric = await seed_catalog(self.session)
        await self.session.commit()
        await self.session.execute(IngestionJob.__table__.update().values(status=SUCCEEDED))
        await self.session.commit()
        metric.label = "Doanh thu ròng"
        await self.session.commit()
        self.assertEqual(
            await self.pending(),
            sorted((str(connection.id), topic) for topic in ("metric", "glossary", "expert_rule")),
        )
        await self.session.execute(IngestionJob.__table__.update().values(status=SUCCEEDED))
        await self.session.commit()
        await self.session.delete(metric)
        await self.session.commit()
        self.assertIn((str(connection.id), "metric"), await self.pending())


class FakeSync:
    calls: list = []
    error: Exception | None = None

    def __init__(self, session, index, embedding) -> None:
        pass

    async def sync(self, connection_id, topics):
        FakeSync.calls.append((connection_id, tuple(topics)))
        if FakeSync.error is not None:
            raise FakeSync.error
        return SimpleNamespace(total=3, indexed=2, unchanged=1, deleted=0)


class FakeClient:
    async def close(self) -> None:
        pass


class WorkerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.database = make_database(self)
        self.factory = self.database.sessions
        FakeSync.calls, FakeSync.error = [], None
        patches = [
            patch("text2sql_service.worker.IngestionService", FakeSync),
            patch("text2sql_service.worker.QdrantRepository", FakeClient),
            patch("text2sql_service.worker.OpenRouterEmbedding", FakeClient),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        self.worker = IngestionWorker(
            self.factory, intervals={topic: 300 for topic in TOPICS}, concurrency=2
        )

    async def asyncSetUp(self) -> None:
        async with self.factory() as session:
            self.connection, *_ = await seed_catalog(session)
            await session.execute(IngestionJob.__table__.delete())
            await IngestionJobRepository(session).enqueue([self.connection.id], ["metric"], EVENT)
            await session.commit()

    async def only_job(self) -> IngestionJob:
        async with self.factory() as session:
            return (await session.scalars(select(IngestionJob))).one()

    async def test_claim_execute_and_finish_records_result(self) -> None:
        claimed = await self.worker.claim()
        self.assertEqual(claimed[1:], (self.connection.id, "metric"))
        self.assertIsNone(await self.worker.claim())
        await self.worker.execute(*claimed)
        job = await self.only_job()
        self.assertEqual(job.status, SUCCEEDED)
        self.assertEqual((job.result["indexed"], job.result["unchanged"]), (2, 1))
        self.assertEqual(FakeSync.calls, [(self.connection.id, ("metric",))])

    async def test_failed_sync_is_retried_without_leaking_details(self) -> None:
        FakeSync.error = Text2SqlIndexUnavailableError()
        await self.worker.execute(*await self.worker.claim())
        job = await self.only_job()
        self.assertEqual((job.status, job.attempts), (PENDING, 1))
        self.assertTrue(job.last_error.startswith("text2sql_index_unavailable"))
        FakeSync.error = RuntimeError("password=secret")
        async with self.factory() as session:
            (await session.scalars(select(IngestionJob))).one().run_after = utcnow() - timedelta(
                seconds=1
            )
            await session.commit()
        await self.worker.execute(*await self.worker.claim())
        self.assertEqual((await self.only_job()).last_error, "RuntimeError")

    async def test_schedule_creates_jobs_for_each_topic_once(self) -> None:
        await self.worker.schedule_due_topics()
        await self.worker.schedule_due_topics()
        async with self.factory() as session:
            scheduled = [
                job.topic
                for job in await session.scalars(select(IngestionJob))
                if job.source == SCHEDULE
            ]
        self.assertEqual(sorted(scheduled), sorted(topic for topic in TOPICS if topic != "metric"))

    async def test_run_survives_a_failing_tick_and_waits_for_jobs_on_stop(self) -> None:
        ticks = []
        real = self.worker.tick

        async def tick() -> None:
            ticks.append(1)
            if len(ticks) == 1:
                raise ConnectionError()
            await real()
            self.worker.stop_event.set()

        self.worker.tick = tick
        with patch.object(settings, "text2sql_worker_poll_seconds", 0.01):
            await asyncio.wait_for(self.worker.run(), 10)
        self.assertEqual(len(ticks), 2)
        async with self.factory() as session:
            statuses = {
                (job.topic, job.status)
                for job in await session.scalars(select(IngestionJob))
                if job.topic == "metric" and job.source == EVENT
            }
        self.assertEqual(statuses, {("metric", SUCCEEDED)})

    async def test_topic_interval_parsing(self) -> None:
        self.assertEqual(parse_topic_intervals("")["metric"], 300)
        self.assertEqual(parse_topic_intervals("metric=60, glossary=45")["glossary"], 45)
        for bad in ("metric", "metric=abc", "unknown=60", "metric=5"):
            with self.assertRaises(ValueError):
                parse_topic_intervals(bad)


if __name__ == "__main__":
    unittest.main()
