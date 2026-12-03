import uuid
from datetime import UTC, date, datetime, time, timedelta, timezone

from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings

from ..dependencies import Member
from ..models import Home, Meter, Province
from ..schemas import HomeRead, HomeUpdate, KeptLevel, PrivacyOverview
from ..utils import DemoHomeReadOnlyError, HomeOwnerRequiredError, UnknownProvinceError

ICT = timezone(timedelta(hours=7))
# Required columns: null in a patch means "not sent", never "clear".
REQUIRED = {"name", "billing_cycle_day"}


async def read_home(db: AsyncSession, member: Member) -> HomeRead:
    home = await db.get(Home, member.home_id)
    computed = {"role", "detail", "ai_detail_effective"}
    fields = {k: getattr(home, k) for k in HomeRead.model_fields if k not in computed}
    fields |= {
        "role": member.role,
        "detail": member.detail,
        "ai_detail_effective": ai_detail(home, member),
    }
    return HomeRead.model_validate(fields)


def ai_detail(home: Home, member: Member | None = None) -> str:
    """The level Wappi uses: the home's choice, else the system default; never finer than what the
    asking member may see."""
    if member is not None and member.detail == "daily":
        return "daily"
    return home.ai_detail or settings.copilot_ai_detail_default


async def update_home(db: AsyncSession, member: Member, patch: HomeUpdate) -> HomeRead:
    if member.role != "owner":
        raise HomeOwnerRequiredError
    data = {
        k: v
        for k, v in patch.model_dump(exclude_unset=True).items()
        if v is not None or k not in REQUIRED
    }
    code = data.get("province_code")
    if code is not None and await db.get(Province, code) is None:
        raise UnknownProvinceError
    home = await db.get(Home, member.home_id)
    for name, value in data.items():
        setattr(home, name, value)
    await db.commit()
    if "billing_cycle_day" in data:
        # Lazy: billing reads homes through home.api, so a top-level import would be a cycle.
        from app.modules.billing.api import forget_device_forecasts

        forget_device_forecasts(home.id)
    await db.refresh(home)  # answer what was stored (numeric(8,2) pads 72.5 to 72.50)
    return await read_home(db, member)


async def provinces(db: AsyncSession) -> list[Province]:
    return list(await db.scalars(select(Province).order_by(Province.name)))


async def privacy_overview(db: AsyncSession, member: Member, demo: bool = False) -> PrivacyOverview:
    from app.modules.energy.api import kept_history  # lazy: see erase_history

    home = await db.get(Home, member.home_id)
    erased = home.history_erased_before
    return PrivacyOverview(
        levels=[
            KeptLevel(level=level, keep_days=days, oldest=oldest)
            for level, days, oldest in await kept_history(db, home.id)
        ],
        erased_before=erased.astimezone(ICT).date() if erased else None,
        can_erase=member.role == "owner" and not demo,
    )


async def erase_history(
    db: AsyncSession, member: Member, before: date | None, demo: bool = False
) -> None:
    """Owner only: the home's measurements before `before` (all when None), and what was derived
    from them. Bills follow the daily totals: a cycle wholly older goes, a cut one turns partial."""
    if member.role != "owner":
        raise HomeOwnerRequiredError
    if demo:
        raise DemoHomeReadOnlyError
    # Lazy: energy and billing read homes through home.api, so a top-level import is a cycle.
    from app.modules.billing.api import forget_device_forecasts, refresh_bills
    from app.modules.energy.api import erase_home_history

    now = datetime.now(UTC)
    cut = now if before is None else min(now, datetime.combine(before, time(), ICT))
    home = await db.get(Home, member.home_id)
    await erase_home_history(db, member.home_id, cut)
    await db.execute(  # text2sql's copy drops them too
        text("INSERT INTO public.tb_erased_home (home_id, before) VALUES (:h, :t)"),
        {"h": member.home_id, "t": cut},
    )
    home.history_erased_before = max(cut, home.history_erased_before or cut)
    await db.flush()
    await refresh_bills(db, member.home_id, now)
    await db.commit()
    forget_device_forecasts(member.home_id)


async def erase_home(db: AsyncSession, home_id: uuid.UUID) -> None:
    """Deletes a home with its readings and aggregates (idempotent: no such home is done).
    Temporary until the M3.2 erase; the account service asks when a home's only member leaves."""
    from app.modules.energy.api import erase_home_readings  # lazy: energy reads homes via home.api

    await erase_home_readings(db, home_id)
    # Rows with no cascade: the AI dimensions (a copy of the home) and the ingest history.
    for sql in (
        "DELETE FROM ai.dim_device WHERE home_key IN "
        "(SELECT home_key FROM ai.dim_home WHERE source_home_id = :h)",
        "DELETE FROM ai.dim_home WHERE source_home_id = :h",
        "DELETE FROM public.tb_ingest_batch WHERE home_id = :h",
    ):
        await db.execute(text(sql), {"h": home_id})
    # The hardware outlives the household: it goes back to nobody (the invites cascade).
    # shortcut: NILM bundles of this home stay on disk; today they are trained from public
    # datasets only. Delete them here once a real home's readings train one.
    await db.execute(
        update(Meter).where(Meter.home_id == home_id).values(home_id=None, last_seen_at=None)
    )
    await db.execute(delete(Home).where(Home.id == home_id))
    await db.commit()
