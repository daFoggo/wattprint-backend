import uuid
from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy import select
from wattprint_common.exceptions import NotFoundError, UnprocessableError
from wattprint_common.identity import require_service_key

from app.dependencies import DbSession

from ..models import Alert
from ..services.weekly import weekly_summary

router = APIRouter(
    prefix="/internal",
    tags=["internal"],
    include_in_schema=False,
    dependencies=[require_service_key],
)


@router.get("/homes/{home_id}/weekly-summary", summary="Numbers of the weekly mail")
async def read_weekly_summary(
    home_id: uuid.UUID, week: str, db: DbSession, user_id: uuid.UUID | None = None
) -> dict:
    try:
        return await weekly_summary(db, home_id, week, datetime.now(UTC), user_id)
    except ValueError:
        raise UnprocessableError("week must look like 2026-W47", code="bad_week") from None


@router.get("/alerts/{alert_id}/status", summary="Is an alert still open")
async def alert_status(alert_id: uuid.UUID, db: DbSession) -> dict:
    status = await db.scalar(select(Alert.status).where(Alert.id == alert_id))
    if status is None:
        raise NotFoundError("Alert not found", code="alert_not_found")
    return {"status": status}
