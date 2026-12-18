"""Away periods: stretches of a day or more when a home ran on standby only, found from its own
history (spec docs/work/2026-12-18-away-detection). No dates, calendars or per-home settings."""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

HISTORY = timedelta(days=28)  # read before the window: the home's own floor and usual day
MAX_WINDOW = timedelta(days=90)
FULL_HOUR_MIN = 54  # an hour counts when the meter reported 90 % of it
FULL_DAY_HOURS = 22
MIN_DAYS = 7  # full days of history before anything is called away
FLOOR_Q = 0.05  # the home's standby: p10 already reaches heated nights
QUIET_RATIO, QUIET_PLUS_W = 1.5, 50.0
APPLIANCE_W = 1000.0  # a minute this far over the floor is a kettle, an AC, a washer: someone in
MIN_HOURS = 24  # an away period lasts at least a full day
LOW_RATIO = 0.5  # its kWh per day under half the home's median day
FLAT_SHARE = 0.5  # quiet over half the time: a flat home, never marked away
DAY_HOURS = 18  # a local day counts as away (daily view) with this many away hours


@dataclass(frozen=True)
class Away:
    start: datetime
    end: datetime
    confidence: float
    kind: str = "away"


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """[start, end) index pairs of the True stretches."""
    edges = np.diff(np.concatenate(([0], mask.astype(np.int8), [0])))
    return list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1), strict=True))


def find_away(hours: pd.DataFrame) -> list[Away]:
    """Away runs in an hourly frame (UTC index, columns avg_w, min_w, max_w; NaN when unknown).
    An hour whose max equals its min is a held reading, unknown too. Every threshold comes from
    the 28 days before the hour or the run (trailing), so a run is found the same whatever span
    the caller read, as long as it holds those 28 days."""
    if hours.empty:
        return []
    f = hours.asfreq("h")  # a missing hour is a gap, never quiet
    avg = f["avg_w"].where(f["max_w"] - f["min_w"] >= 1)
    known = avg.notna()
    floor = avg.rolling(HISTORY, min_periods=1).quantile(FLOOR_Q)
    limit = floor * QUIET_RATIO + QUIET_PLUS_W
    smooth = avg.rolling(3, center=True, min_periods=1).mean()
    quiet = known & (smooth <= limit) & (f["max_w"] <= floor + APPLIANCE_W)
    raw = (avg <= limit).to_numpy()
    day = f.index.floor("D")  # UTC days: only history counts and medians, never shown
    full = known.groupby(day).sum()
    days_kwh = (avg.fillna(0) / 1000).groupby(day).sum()[full >= FULL_DAY_HOURS]
    out = []
    usual = pd.Series(True, index=f.index)  # not inside a run already found: a trip is no usual
    for lo, hi in _runs(quiet.to_numpy()):
        while lo < hi and not raw[lo]:  # the centred mean leaks past each edge: trim it back
            lo += 1
        while hi > lo and not raw[hi - 1]:
            hi -= 1
        n = int(hi - lo)
        if n < MIN_HOURS:
            continue
        before = slice(f.index[lo] - HISTORY, f.index[lo] - timedelta(hours=1))
        gone = (~usual).groupby(day).sum() >= DAY_HOURS
        past = days_kwh[
            (days_kwh.index >= before.start)
            & (days_kwh.index < f.index[lo].floor("D"))
            & ~gone.reindex(days_kwh.index).to_numpy()
        ]
        q, k = (quiet & usual)[before].sum(), (known & usual)[before].sum()
        if len(past) < MIN_DAYS or q > FLAT_SHARE * k:
            continue  # a new home, or one kept flat by always-on loads: never marked away
        typical = float(past.median())
        if typical <= 0:
            continue
        ratio = float(avg.iloc[lo:hi].mean()) * 24 / 1000 / typical
        if ratio >= LOW_RATIO:
            continue
        depth = 1 - ratio / LOW_RATIO
        conf = 0.5 + 0.25 * depth + 0.25 * min(1.0, n / 72)
        start = f.index[lo].to_pydatetime()
        usual.iloc[lo:hi] = False
        out.append(Away(start, start + timedelta(hours=n), round(conf, 2)))
    return out


def whole_days(periods: list[Away], tz: str, today: date) -> list[Away]:
    """The local days before `today` with 18 or more away hours, merged, midnight to midnight:
    what a member who sees days only is shown (hours would tell when people come and go)."""
    hours: dict[date, float] = {}
    conf: dict[date, float] = {}
    for p in periods:
        for ts in pd.date_range(p.start, p.end, freq="h", inclusive="left"):
            d = ts.tz_convert(tz).date()
            hours[d] = hours.get(d, 0) + 1
            conf[d] = max(conf.get(d, 0.0), p.confidence)
    days = sorted(d for d, n in hours.items() if n >= DAY_HOURS and d < today)
    out: list[Away] = []
    for d in days:
        start = pd.Timestamp(d).tz_localize(tz).tz_convert("UTC").to_pydatetime()
        end = pd.Timestamp(d + timedelta(days=1)).tz_localize(tz).tz_convert("UTC").to_pydatetime()
        if out and out[-1].end == start:
            last = out[-1]
            out[-1] = Away(last.start, end, max(last.confidence, conf[d]))
        else:
            out.append(Away(start, end, conf[d]))
    return out


async def _hourly(s: AsyncSession, home_id: uuid.UUID, lo: datetime, hi: datetime):
    rows = (
        await s.execute(
            text(
                "SELECT r.bucket, r.avg_w, r.min_w, r.max_w, r.covered_minutes AS cov "
                "FROM public.reading_1h r JOIN public.tb_series x USING (series_id) "
                "WHERE x.home_id = :h AND x.kind = 'main' AND x.metric = 'power_w' "
                "AND r.bucket >= :lo AND r.bucket < :hi ORDER BY r.bucket"
            ),
            {"h": home_id, "lo": lo, "hi": hi},
        )
    ).all()
    good = [r for r in rows if (r.cov or 0) >= FULL_HOUR_MIN]
    return pd.DataFrame(
        [(float(r.avg_w), float(r.min_w), float(r.max_w)) for r in good],
        index=pd.DatetimeIndex([pd.Timestamp(r.bucket) for r in good]),
        columns=["avg_w", "min_w", "max_w"],
    )


async def away_periods(
    s: AsyncSession,
    home_id: uuid.UUID,
    since: datetime,
    until: datetime,
    daily: bool = False,
    now: datetime | None = None,
) -> list[Away]:
    """The away runs overlapping [since, until), whole as far as the data read reaches (from 28
    days before `since`, the home's own history, to `until`); when `daily`, the `whole_days`
    of the days already over at `now`."""
    if since.tzinfo is None or until.tzinfo is None:
        raise ValueError("since and until must carry a timezone")
    if not since < until or until - since > MAX_WINDOW:
        raise ValueError("the window must be non-empty and at most 90 days")
    found = find_away(await _hourly(s, home_id, since - HISTORY, until))
    if daily:
        tz = await s.scalar(
            text("SELECT timezone FROM public.tb_home WHERE id = :h"), {"h": home_id}
        )
        today = (now or datetime.now(UTC)).astimezone(ZoneInfo(tz)).date()
        found = whole_days(found, tz, today)
    return [p for p in found if p.end > since and p.start < until]


async def away_hours(s: AsyncSession, home_id: uuid.UUID, lo: datetime, hi: datetime) -> pd.Series:
    """True for each hour of [lo, hi) inside an away run (UTC hourly index); for the baselines
    that must not learn an empty house as the usual."""
    index = pd.date_range(
        pd.Timestamp(lo).tz_convert("UTC").floor("h"),
        pd.Timestamp(hi).tz_convert("UTC"),
        freq="h",
        inclusive="left",
    )
    out = pd.Series(False, index=index)
    if not len(index):
        return out
    for p in find_away(await _hourly(s, home_id, index[0] - HISTORY, hi)):
        out[(index >= pd.Timestamp(p.start)) & (index < pd.Timestamp(p.end))] = True
    return out
