import re
import uuid
from datetime import UTC, date, datetime, timedelta, timezone

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.billing.api import current_bill

from ..models import Alert
from .plans import current_plan, progress

ICT = timezone(timedelta(hours=7))
WEEK = re.compile(r"^(\d{4})-W(\d{2})$")


def week_start(week: str) -> datetime:
    """Monday 00:00 ICT of an ISO week ('2026-W47') as UTC; ValueError when it is not one."""
    m = WEEK.match(week)
    if not m:
        raise ValueError(week)
    monday: date = date.fromisocalendar(int(m[1]), int(m[2]), 1)
    return datetime(monday.year, monday.month, monday.day, tzinfo=ICT).astimezone(UTC)


async def _week_kwh(s: AsyncSession, home_id: uuid.UUID, lo: datetime, hi: datetime) -> float:
    wh = await s.scalar(
        text(
            "SELECT sum(r.energy_wh) FROM public.reading_1d r JOIN public.tb_series s "
            "USING (series_id) WHERE s.home_id = :h AND s.kind = 'main' AND s.metric = 'power_w' "
            "AND r.bucket >= :lo AND r.bucket < :hi"
        ),
        {"h": home_id, "lo": lo, "hi": hi},
    )
    return float(wh or 0) / 1000


async def weekly_summary(
    s: AsyncSession, home_id: uuid.UUID, week: str, now: datetime, user_id: uuid.UUID | None = None
) -> dict:
    """The numbers of the weekly mail: kwh_last is the week before `week`, kwh_before the one before
    that; the bill is the current cycle (None without a tariff); `plan` the progress of the
    member's running savings plan, only when they have one (plans are per person)."""
    start = week_start(week)
    last = await _week_kwh(s, home_id, start - timedelta(days=7), start)
    before = await _week_kwh(s, home_id, start - timedelta(days=14), start - timedelta(days=7))
    try:
        bill = await current_bill(s, home_id, now)
        bill_kwh, bill_amount = float(bill.kwh), float(bill.amount_total)
    except LookupError:
        bill_kwh = bill_amount = None
    n_open = await s.scalar(
        select(func.count()).where(Alert.home_id == home_id, Alert.status == "open")
    )
    plan = user_id and await current_plan(s, user_id, home_id)
    return {
        **({"plan": progress(plan, now.astimezone(ICT).date())} if plan else {}),
        "kwh_last": last,
        "kwh_before": before,
        "bill_kwh": bill_kwh,
        "bill_amount_vnd": bill_amount,
        "open_alerts": n_open or 0,
    }
