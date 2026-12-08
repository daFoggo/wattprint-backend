from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from wattprint_common.exceptions import errors

from text2sql_service.database import DbSession
from text2sql_service.modules.database_connection.api import (
    DatabaseConnection,
)

from ..dependencies import IndexServices, get_index_services
from ..models.ingestion_job import MANUAL
from ..repositories import IngestionJobRepository
from ..schemas import (
    CandidateOut,
    JobEnqueueIn,
    JobEnqueueOut,
    JobOut,
    JobStatus,
    RetrieveIn,
    RetrieveOut,
    SyncIn,
    SyncOut,
)
from ..services import IngestionService, RetrievalService
from ..utils.exceptions import Text2SqlConnectionNotFoundError
from ..utils.topics import TOPICS

router = APIRouter(
    responses=errors(
        {
            400: "text2sql_invalid_request",
            401: "unauthorized, text2sql_claim_rejected",
            404: "text2sql_connection_not_found, text2sql_clarification_not_found",
            503: "text2sql_index_unavailable, text2sql_agent_unavailable, text2sql_query_failed",
        }
    )
)

ServiceDep = Annotated[IndexServices, Depends(get_index_services)]


@router.post("/ingestion/sync", response_model=SyncOut)
async def sync_index(body: SyncIn, services: ServiceDep) -> SyncOut:
    index, embedding, session = services
    result = await IngestionService(session, index, embedding).sync(
        body.connection_id, body.topics or TOPICS
    )
    return SyncOut(
        connection_id=result.connection_id,
        topics=list(result.topics),
        total=result.total,
        indexed=result.indexed,
        unchanged=result.unchanged,
        deleted=result.deleted,
    )


@router.post("/ingestion/jobs", response_model=JobEnqueueOut, status_code=status.HTTP_202_ACCEPTED)
async def enqueue_ingestion(body: JobEnqueueIn, session: DbSession) -> JobEnqueueOut:
    if await session.get(DatabaseConnection, body.connection_id) is None:
        raise Text2SqlConnectionNotFoundError()
    topics = body.topics or list(TOPICS)
    await IngestionJobRepository(session).enqueue([body.connection_id], topics, MANUAL)
    await session.commit()
    return JobEnqueueOut(connection_id=body.connection_id, topics=topics)


@router.get("/ingestion/jobs", response_model=list[JobOut])
async def list_ingestion_jobs(
    session: DbSession,
    connection_id: UUID | None = None,
    job_status: Annotated[JobStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[JobOut]:
    jobs = await IngestionJobRepository(session).list_recent(connection_id, job_status, limit)
    return [JobOut.model_validate(job) for job in jobs]


@router.post("/retrieve", response_model=RetrieveOut)
async def retrieve_metrics(body: RetrieveIn, services: ServiceDep) -> RetrieveOut:
    index, embedding, session = services
    candidates = await RetrievalService(session, index, embedding).top_metrics(
        body.connection_id, body.question, body.k
    )
    return RetrieveOut(
        candidates=[CandidateOut.model_validate(candidate.__dict__) for candidate in candidates]
    )
