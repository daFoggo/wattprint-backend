import inspect
import logging
import statistics
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pandas as pd
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common import claims, outbound
from wattprint_common.exceptions import AppError
from wattprint_common.http import ServiceClient

from app.config import settings
from app.modules.billing.api import (
    bill_history,
    current_bill,
    cycle_start,
    device_forecasts,
    forecast_bill,
)
from app.modules.energy.api import away_periods, device_breakdown, stored_weather, weather_at
from app.modules.expect.api import expected, hourly_actual
from app.modules.home.api import Device, Home, Province
from app.modules.insight.api import (
    Alert,
    PlanError,
    Watch,
    WatchError,
    cancel_watch,
    cohort_for,
    create_plan,
    create_watch,
    current_plan,
    list_alerts,
    list_watches,
    progress,
    record_feedback,
)

from ..schemas import (
    CompareWidget,
    DevicesWidget,
    ForecastWidget,
    PeersWidget,
    PlanAction,
    PlanProgressWidget,
    PlanWidget,
    Slice,
    StandbyWidget,
    WatchWidget,
    WeatherWidget,
    Widget,
)

log = logging.getLogger("tools")
ICT = timezone(timedelta(hours=7))
TIERS = ("measured", "document", "estimated", "inferred")  # most to least certain
MAX_ROWS_TO_LLM = 30


@dataclass
class Ctx:
    session: AsyncSession
    home_id: uuid.UUID
    now: datetime
    lang: str
    # A long tool's progress, shown as steps while it runs: report(label, detail).
    report: Callable[[str, str], None] = lambda label, detail: None
    user_id: uuid.UUID | None = None  # who asks: a watch is theirs
    question: str = ""
    read_only: bool = False  # a demo viewer: the tools in WRITES answer an error instead
    detail: str = "daily"  # how fine the numbers sent to the model may be: 'daily' or 'hourly'
    dry_run: bool = False  # a write checks everything and answers what it would do, saving nothing
    # A custom watch's query made at propose time. It is never a tool argument, so the model
    # cannot supply it; only the service-key route sets it.
    sql: str | None = None
    # Undo of start_plan: stop_plan deletes a plan with no frozen day. Never a tool argument.
    discard: bool = False


@dataclass
class Outcome:
    """A tool's result: `data` goes to the model; the rest builds the reply, never the model."""

    data: Any
    detail: str  # the trace's line under the step
    tier: str = "measured"
    sources: list[str] = field(default_factory=list)
    widgets: list[Widget] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    sql: str | None = None


def _today(ctx: Ctx) -> date:
    return ctx.now.astimezone(ICT).date()


def _midnight(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=ICT).astimezone(UTC)


def _f(x: Decimal | float | None, digits: int = 2) -> float | None:
    return None if x is None else round(float(x), digits)


def vi(ctx: Ctx, vi: str, en: str) -> str:
    return vi if ctx.lang == "vi" else en


async def _avg_price(ctx: Ctx) -> float | None:
    """VND per kWh of the running cycle, VAT included; None without a tariff or any kWh yet."""
    try:
        bill = await current_bill(ctx.session, ctx.home_id, ctx.now)
    except LookupError:
        return None
    return float(bill.amount_total / bill.kwh) if bill.kwh else None


async def _daily_kwh(ctx: Ctx, lo: date, hi: date) -> dict[date, float]:
    """Main-meter kWh per local day in [lo, hi)."""
    rows = await ctx.session.execute(
        text(
            "SELECT r.bucket, sum(r.energy_wh) / 1000 AS kwh FROM public.reading_1d r "
            "JOIN public.tb_series s USING (series_id) WHERE s.home_id = :h AND s.kind = 'main' "
            "AND s.metric = 'power_w' AND r.bucket >= :lo AND r.bucket < :hi GROUP BY r.bucket"
        ),
        {"h": ctx.home_id, "lo": _midnight(lo), "hi": _midnight(hi)},
    )
    return {r.bucket.astimezone(ICT).date(): float(r.kwh) for r in rows}


async def _away(ctx: Ctx, *spans: tuple[datetime, datetime]) -> list[dict[str, Any]]:
    """The home's away periods (a day or more on standby only) overlapping the compared spans,
    whole days for a daily-detail member: so Wappi can say "you were away", not "you saved"."""
    spans = tuple((lo, hi) for lo, hi in spans if lo < hi)
    if not spans:
        return []
    found = [  # one read over both, so a trip across them comes back once, whole
        p
        for p in await away_periods(
            ctx.session,
            ctx.home_id,
            min(lo for lo, _ in spans),
            max(hi for _, hi in spans),
            daily=ctx.detail != "hourly",
            now=ctx.now,
        )
        if any(p.end > lo and p.start < hi for lo, hi in spans)
    ]
    return [
        {
            "from": p.start.astimezone(ICT).isoformat(timespec="minutes"),
            "to": p.end.astimezone(ICT).isoformat(timespec="minutes"),
            "confidence": p.confidence,
        }
        for p in found
    ]


async def devices_breakdown(ctx: Ctx, days: int = 30) -> Outcome:
    days = max(1, min(int(days), 90))
    since = _midnight(_today(ctx) - timedelta(days=days - 1))
    parts = await device_breakdown(ctx.session, ctx.home_id, since, ctx.now)
    names = dict(
        (
            await ctx.session.execute(
                select(Device.id, Device.name).where(Device.home_id == ctx.home_id)
            )
        ).all()
    )
    rows = [
        {"id": str(p.device_id), "name": names.get(p.device_id, "?"), "kwh": _f(p.kwh, 1)}
        for p in parts
    ]
    return Outcome(
        data={
            "days": days,
            "devices": rows,
            "note": "estimates of the device recognition model; 'Other' = not recognised",
        },
        detail=vi(
            ctx,
            f"Mô hình nhận diện thiết bị · {days} ngày",
            f"Device recognition model · {days} days",
        ),
        tier="estimated",
        sources=["nilm"],
        widgets=[
            DevicesWidget(slices=[Slice(id=r["id"], label=r["name"], value=r["kwh"]) for r in rows])
        ],
        links=["devices"],
    )


async def bill_now(ctx: Ctx) -> Outcome:
    try:
        b = await current_bill(ctx.session, ctx.home_id, ctx.now)
    except LookupError:
        return Outcome({"error": "the home has no tariff plan"}, "tb_bill")
    return Outcome(
        data={
            "period": [str(b.period_start), str(b.period_end)],
            "kwh": _f(b.kwh, 1),
            "amount_vnd_with_vat": _f(b.amount_total, 0),
            "vat_rate": _f(b.vat_rate, 3),
            "current_tier": b.tier_no,
            "tiers": [
                {
                    "tier": t.tier_no,
                    "from_kwh": _f(t.from_kwh, 0),
                    "to_kwh": _f(t.to_kwh, 0),
                    "price_per_kwh": _f(t.price_per_kwh, 0),
                    "kwh_used": _f(t.kwh, 1),
                }
                for t in b.tiers
            ],
            "today": {"kwh": _f(b.today_kwh, 2), "vnd": _f(b.today_amount, 0)},
            "data_coverage": _f(b.coverage, 2),
        },
        detail=vi(ctx, "Công tơ tổng · biểu giá bậc thang", "Main meter · tiered tariff"),
        sources=["tariff", "meter"],
        links=["bill"],
    )


def forecast_data(b, f) -> dict[str, Any]:
    """What Wappi reads of a forecast: the middle, the P10–P90 range, the tier's odds and why it
    moved since yesterday (VND parts)."""
    return {
        "period_end": str(f.period_end),
        "kwh_so_far": _f(b.kwh, 1),
        "kwh_at_end": _f(f.kwh, 1),
        "kwh_range": [_f(f.kwh_p10, 1), _f(f.kwh_p90, 1)],
        "amount_vnd_with_vat_at_end": _f(f.amount, 0),
        "amount_vnd_range": [_f(f.amount_p10, 0), _f(f.amount_p90, 0)],
        "tier_at_end": f.tier_no,
        "next_tier": (
            {
                "tier": f.next.tier_no,
                "from_kwh": _f(f.next.from_kwh, 0),
                "on": str(f.next.on),
                "probability": f.next.probability,
            }
            if f.next
            else None
        ),
        "change": (
            {
                "amount_vnd": _f(f.change.amount, 0),
                "parts_vnd": {k: _f(v, 0) for k, v in f.change.parts.items()},
            }
            if f.change
            else None
        ),
        "accuracy": (
            {
                "source": f.accuracy.source,
                "error_pct": f.accuracy.error_pct,
                "cycles": f.accuracy.cycles,
            }
            if f.accuracy
            else None
        ),
        "simulated": f.simulated or [],
        "method": (
            "contextual model (weather, calendar, routine), range P10-P90"
            if f.method == "context"
            else f"same weekday average of the last {f.basis_days} full days"
        ),
    }


async def bill_forecast(ctx: Ctx) -> Outcome:
    try:
        b = await current_bill(ctx.session, ctx.home_id, ctx.now)
        f = await forecast_bill(ctx.session, ctx.home_id, ctx.now)
    except LookupError:
        return Outcome({"error": "the home has no tariff plan"}, "forecast")
    if f is None:
        return Outcome({"error": "fewer than 7 full days of readings: no forecast yet"}, "forecast")
    current = next(t for t in b.tiers if t.tier_no == b.tier_no)
    limit = f.next.from_kwh if f.next else current.to_kwh
    context = f.method == "context"
    return Outcome(
        data=forecast_data(b, f),
        detail=(
            vi(
                ctx,
                "Mô hình theo thời tiết, lịch · biểu giá",
                "Weather and calendar model · tariff",
            )
            if context
            else vi(ctx, "Trung bình theo thứ · biểu giá", "Weekday average · tariff")
        ),
        tier="estimated",
        sources=["tariff", "meter", "model"] if context else ["tariff", "meter"],
        widgets=[
            ForecastWidget(
                used=_f(b.kwh, 1), limit=_f(limit, 0), kwh=_f(f.kwh, 1), vnd=_f(f.amount, 0)
            )
        ],
        links=["bill"],
    )


GROUPS = ("weather", "calendar", "occupancy", "trend")


def device_view(d) -> dict[str, Any]:
    """One device's forecast as the model reads it: every figure computed, none to invent."""
    return {
        "device": d.name,
        "simulated": d.simulated,
        "to_cycle_end": {
            "kwh": _f(d.kwh, 1),
            "vnd": _f(d.amount, 0),
            "kwh_range": [_f(d.kwh_p10, 1), _f(d.kwh_p90, 1)],
        },
        "next_days": [
            {"date": x.date.isoformat(), "kwh": _f(x.kwh, 2), "vnd": _f(x.amount, 0)}
            for x in d.next_days
        ],
        "from": "its own model (weather, calendar, routine)"
        if d.method == "model"
        else "its usual for the weekday and hour over the last 4 weeks",
        "certainty": d.confidence,
        "tried_on": {"days": d.backtest_days, "mean_error_pct": d.error_pct},
        "against_usual": None
        if d.explain is None
        else {
            "usual_kwh_day": _f(d.explain.usual_kwh_day, 2),
            "next_7_days_kwh_day": _f(d.explain.forecast_kwh_day, 2),
            "reasons_known": d.explain.explainable,
            "why": [
                {
                    "factor": x.key,
                    "kwh_day": _f(x.kwh_day, 2),
                    "vnd_7_days": _f(x.amount, 0),
                    "ahead": x.now,
                    "last_28_days": x.before,
                    **(
                        {"last_week_c": x.recent_temp, "last_28_days_c": x.usual_temp}
                        if x.recent_temp is not None
                        else {}
                    ),
                }
                for x in d.explain.factors
            ],
        },
        "advice": [
            {
                "id": f"{d.device_id}.{a.key}",  # what propose_plan takes
                "what": a.key,
                "saves_vnd": _f(a.saved_amount, 0),
                "saves_kwh": _f(a.saved_kwh, 1),
                "keeps_out_of_tier": a.avoids_tier,
                **a.params,
            }
            for a in d.advice
        ],
    }


async def device_forecast(ctx: Ctx, device: str | None = None) -> Outcome:
    try:
        got = await device_forecasts(ctx.session, ctx.home_id, ctx.now)
    except LookupError:
        return Outcome({"error": "the home has no tariff plan"}, "forecast")
    if got is None:
        return Outcome({"error": "fewer than 7 full days of readings: no forecast yet"}, "forecast")
    rows = got.devices
    if device:
        rows = [d for d in rows if device.casefold() in d.name.casefold()] or rows
    return Outcome(
        data={"cycle_ends": got.period_end.isoformat(), "devices": [device_view(d) for d in rows]},
        detail=vi(ctx, "Mô hình theo thiết bị · biểu giá", "Per-device model · tariff"),
        tier="estimated",
        sources=["nilm", "model", "tariff"],
        links=["devices"],
    )


def explain_parts(cur: pd.DataFrame, prev: pd.DataFrame) -> dict[str, Any]:
    """Actual against expected for a period, and its change from the previous one split by what
    moved the model's expectation (weather, calendar, routine, trend); the rest is unexplained."""
    actual, previous = float(cur["kwh"].sum()), float(prev["kwh"].sum())
    change = actual - previous
    parts = {g: float(cur[f"c_{g}"].sum() - prev[f"c_{g}"].sum()) for g in GROUPS}
    parts["unexplained"] = change - sum(parts.values())
    return {
        "actual_kwh": round(actual, 1),
        "expected_kwh": round(float(cur["p50"].sum()), 1),
        "previous_actual_kwh": round(previous, 1),
        "change_kwh": round(change, 1),
        "parts_kwh": {k: round(v, 2) for k, v in parts.items()},
    }


def align(
    cur: pd.DataFrame, prev: pd.DataFrame, lo: datetime, prev_lo: datetime
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The two periods on the same hours from their start, each known in both: a recording gap
    in one must not read as a change in usage."""
    a = cur.dropna(subset=["kwh"]).set_axis(cur.dropna(subset=["kwh"]).index - lo)
    b = prev.dropna(subset=["kwh"]).set_axis(prev.dropna(subset=["kwh"]).index - prev_lo)
    both = a.index.intersection(b.index)
    return a.loc[both], b.loc[both]


async def _period_frame(ctx: Ctx, lo: datetime, hi: datetime) -> pd.DataFrame:
    exp = await expected(ctx.session, ctx.home_id, lo, hi)
    if exp.empty:
        return exp
    exp["kwh"] = (await hourly_actual(ctx.session, ctx.home_id, lo, hi)).reindex(exp.index)
    return exp


async def explain_usage(ctx: Ctx, period: str = "cycle") -> Outcome:
    now = ctx.now or datetime.now(UTC)
    hour = now.replace(minute=0, second=0, microsecond=0)
    local = now.astimezone(ICT)
    midnight = datetime(local.year, local.month, local.day, tzinfo=ICT).astimezone(UTC)
    if ctx.detail != "hourly":
        # Whole days only: a span ending at this hour, asked hour after hour, rebuilds the hours
        # of today and of the period it is compared with (D9-1).
        if period == "today":
            return Outcome(
                {
                    "error": "Wappi is on daily detail here, so today's hours are not compared; "
                    "ask about this week or cycle (the owner can allow hours in Settings > Privacy)"
                },
                vi(ctx, "Wappi chỉ xem theo ngày", "Wappi sees days only"),
            )
        hour = midnight
    if period == "today":
        span, lo = hour - midnight, midnight
        prev_lo = lo - timedelta(days=1)
        if not span:  # 00:00-00:59: no whole hour to compare yet, which is not a missing model
            return Outcome(
                {"error": "today has no whole hour yet; ask again after 01:00, or about this week"},
                vi(ctx, "Hôm nay chưa đủ một giờ", "No whole hour today yet"),
            )
    elif period == "week":
        span, lo = timedelta(days=7), midnight - timedelta(days=7)
        prev_lo = lo - span
    else:
        period = "cycle"
        day = await ctx.session.scalar(select(Home.billing_cycle_day).where(Home.id == ctx.home_id))
        start = cycle_start(local.date(), day or 1)
        lo = datetime(start.year, start.month, start.day, tzinfo=ICT).astimezone(UTC)
        span = hour - lo
        prev_start = cycle_start(start - timedelta(days=1), day or 1)
        prev_lo = datetime(
            prev_start.year, prev_start.month, prev_start.day, tzinfo=ICT
        ).astimezone(UTC)
    cur = await _period_frame(ctx, lo, lo + span)
    prev = await _period_frame(ctx, prev_lo, prev_lo + span)
    cur, prev = align(cur, prev, lo, prev_lo) if not (cur.empty or prev.empty) else (cur, prev)
    if cur.empty or prev.empty:
        return Outcome(
            {"error": "no expected-usage model for this home yet (it needs 28 full days)"},
            vi(ctx, "Chưa có mô hình mức dùng", "No usage model yet"),
        )
    return Outcome(
        data={
            "period": period,
            "from": lo.astimezone(ICT).isoformat(timespec="minutes"),
            "previous_from": prev_lo.astimezone(ICT).isoformat(timespec="minutes"),
            **explain_parts(cur, prev),
            "away": await _away(ctx, (prev_lo, prev_lo + span), (lo, lo + span)),
        },
        detail=vi(ctx, "Mô hình mức dùng · công tơ tổng", "Usage model · main meter"),
        tier="estimated",
        sources=["meter", "model"],
        links=["statistics"],
    )


async def bills_past(ctx: Ctx) -> Outcome:
    bills = (await bill_history(ctx.session, ctx.home_id, ctx.now))[-12:]
    return Outcome(
        data=[
            {
                "period": [str(b.period_start), str(b.period_end)],
                "kwh": _f(b.kwh_total, 1),
                "amount_vnd_with_vat": _f(b.amount_total, 0),
                "data_coverage": _f(b.coverage, 2),
            }
            for b in bills
        ]
        or {"error": "no ended billing cycle yet"},
        detail=vi(ctx, "Hóa đơn các kỳ trước", "Past bills"),
        sources=["tariff", "meter"],
        links=["bill"],
    )


async def compare_periods(ctx: Ctx, period: str = "week") -> Outcome:
    today = _today(ctx)
    if period == "cycle":
        day = await ctx.session.scalar(select(Home.billing_cycle_day).where(Home.id == ctx.home_id))
        start = cycle_start(today, day or 1)
        prev = cycle_start(start - timedelta(days=1), day or 1)
        n = (today - start).days  # whole days so far
    else:
        period, n = "week", 7
        start, prev = today - timedelta(days=7), today - timedelta(days=14)
    cur = await _daily_kwh(ctx, start, start + timedelta(days=n))
    old = await _daily_kwh(ctx, prev, prev + timedelta(days=n))
    data = [
        {
            "key": str(start + timedelta(days=i)),
            "current": _f(cur.get(start + timedelta(days=i), 0.0), 1),
            "previous": _f(old.get(prev + timedelta(days=i), 0.0), 1),
        }
        for i in range(n)
    ]
    total = (sum(d["current"] for d in data), sum(d["previous"] for d in data))
    return Outcome(
        data={
            "period": period,
            "days": n,
            "current_from": str(start),
            "previous_from": str(prev),
            "kwh_current": round(total[0], 1),
            "kwh_previous": round(total[1], 1),
            "by_day": data,
            "away": await _away(
                ctx,
                (_midnight(prev), _midnight(prev + timedelta(days=n))),
                (_midnight(start), _midnight(start + timedelta(days=n))),
            ),
        },
        detail=vi(ctx, f"Công tơ tổng · {n} ngày", f"Main meter · {n} days"),
        sources=["meter"],
        widgets=[CompareWidget(period=period, data=data)] if n else [],
        links=["statistics"],
    )


async def weather(ctx: Ctx) -> Outcome:
    home = await ctx.session.get(Home, ctx.home_id)
    province = await ctx.session.get(Province, home.province_code) if home.province_code else None
    if province is None:  # a demo home: its recording site's weather, as the card shows it
        stored = await stored_weather(
            ctx.session, ctx.home_id, ctx.now or datetime.now(UTC), ctx.lang
        )
        if stored is None:
            return Outcome({"error": "the home has no province set (Settings)"}, "OpenWeather")
        place, w = stored
        province = SimpleNamespace(name=place)
        source = "ERA5 qua Open-Meteo" if ctx.lang == "vi" else "ERA5 via Open-Meteo"
    else:
        source = "OpenWeather"
        try:
            w = await weather_at(province.lat, province.lon, ctx.lang)
        except Exception:  # WeatherUnavailableError, or no key
            return Outcome({"error": "weather is unavailable right now"}, "OpenWeather")
    return Outcome(
        data={
            "place": province.name,
            "now": {
                "temp_c": w.now.temp,
                "feels_like_c": w.now.feels_like,
                "humidity_pct": w.now.humidity,
                "sky": w.now.sky.description,
            },
            "next_24h": [
                {
                    "at": datetime.fromtimestamp(s.dt, ICT).strftime("%H:%M"),
                    "temp_c": s.temp,
                    "rain_chance": s.pop,
                }
                for s in w.next
            ],
        },
        detail=f"{source} · {province.name}",
        tier="inferred",
        sources=["weather"],
        widgets=[
            WeatherWidget(
                temp=round(w.now.temp), feels=round(w.now.feels_like), humidity=w.now.humidity
            )
        ],
    )


async def cohort(ctx: Ctx) -> Outcome:
    c = await cohort_for(ctx.session, ctx.home_id)
    if c is None or c.kwh is None:
        why = "fewer than 10 comparable homes" if c is None else "this home lacks data"
        return Outcome({"error": f"no comparison: {why}"}, "cohort_stat")
    median = (float(c.p33) + float(c.p66)) / 2
    return Outcome(
        data={
            "days": c.days,
            "homes": c.homes,
            "compared_with": c.cohort_key,
            "this_home_kwh": _f(c.kwh, 1),
            "percentiles_kwh": {"p10": _f(c.p10, 1), "p90": _f(c.p90, 1)},
            "median_kwh": round(median, 1),
        },
        detail=vi(ctx, f"Nhà tương tự · {c.homes} hộ", f"Similar homes · {c.homes} homes"),
        sources=["cohort"],
        widgets=[
            PeersWidget(you=_f(c.kwh, 1), median=round(median, 1), days=c.days, homes=c.homes)
        ],
        links=["statistics"],
    )


def _when(ctx: Ctx, a) -> dict[str, Any]:
    """An alert's time and figures: its hour at the hourly level, its day at the daily one; no
    minute inside (`at` is a run's start minute), as `copilot_ro.alert` shows them."""
    local = a.ts.astimezone(ICT)
    payload = a.payload or {}
    if ctx.detail == "hourly":
        hour = local.replace(minute=0, second=0, microsecond=0)
        figures = {k: v for k, v in payload.items() if k != "at"}
        return {"since": hour.isoformat(timespec="minutes"), "figures": figures}
    hidden = {"at", "start"} | ({"value"} if payload.get("signal") == "odd_hour" else set())
    figures = {k: v for k, v in payload.items() if k not in hidden}  # odd_hour: value is the hour
    return {"since": local.date().isoformat(), "figures": figures}


async def alerts(ctx: Ctx) -> Outcome:
    rows = [
        (a, d)
        for a, d in await list_alerts(ctx.session, ctx.home_id, None, 10)
        if a.status != "resolved"
    ]
    return Outcome(
        data=[
            {
                "alert_id": str(a.id),  # what alert_feedback takes
                "kind": a.kind,
                "severity": a.severity,
                **_when(ctx, a),
                "device": d.name if d else None,
            }
            for a, d in rows
        ]
        or {"note": "no open alerts"},
        detail=vi(ctx, "Cảnh báo của hệ thống", "System alerts"),
        tier="estimated",
        sources=["nilm"],
        links=["devices"],
    )


def standby_level(watts: list[float]) -> tuple[float, dict | None]:
    """The load to quote (median of the latest 7 nights) and, when the nights before it differ by
    more than a third, the two levels: the answer must say the base load moved, not average it."""
    recent = statistics.median(watts[-7:])
    earlier = watts[:-7]
    if len(earlier) < 3:
        return recent, None
    before = statistics.median(earlier)
    if before and abs(recent - before) / before > 0.34:
        return recent, {"earlier_watts": round(before), "recent_watts": round(recent)}
    return recent, None


async def standby(ctx: Ctx, nights: int = 14) -> Outcome:
    if ctx.detail != "hourly":  # it reads 00:00-05:00 minute by minute, finer than a day
        return Outcome(
            {
                "error": "Wappi is on daily detail here, so night-by-night standby is not "
                "read; the home's owner can allow hourly detail in Settings > Privacy"
            },
            vi(ctx, "Wappi chỉ xem theo ngày", "Wappi sees days only"),
        )
    nights = max(3, min(int(nights), 30))
    last = (ctx.now.astimezone(ICT) - timedelta(hours=5)).date()  # the last night fully over
    rows = await ctx.session.execute(
        text(
            "WITH m AS (SELECT r.bucket, sum(r.avg_w) AS w FROM public.reading_1m r "
            "JOIN public.tb_series s USING (series_id) WHERE s.home_id = :h AND s.kind = 'main' "
            "AND s.metric = 'power_w' AND r.bucket >= :lo AND r.bucket < :hi "
            "AND extract(hour FROM r.bucket AT TIME ZONE 'Asia/Ho_Chi_Minh') < 5 "
            "GROUP BY r.bucket) "
            "SELECT (bucket AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS night, "
            "percentile_cont(0.05) WITHIN GROUP (ORDER BY w) AS p5, count(*) AS n "
            "FROM m GROUP BY night ORDER BY night"
        ),
        {
            "h": ctx.home_id,
            "lo": _midnight(last - timedelta(days=nights - 1)),
            "hi": _midnight(last + timedelta(days=1)),
        },
    )
    watts = [(r.night, float(r.p5)) for r in rows if r.n >= 0.8 * 300]
    if not watts:
        return Outcome({"error": "no full night of readings yet"}, "reading_1m")
    base, shift = standby_level([w for _, w in watts])
    kwh_month = base * 24 * 30 / 1000
    price = await _avg_price(ctx)
    vnd = kwh_month * price if price else None
    return Outcome(
        data={
            "method": "5th percentile of whole-home power, 00:00-05:00, per night",
            "nights": [{"night": str(d), "watts": round(w)} for d, w in watts],
            "typical_watts": round(base),
            "typical_is": "median of the latest nights, so it follows a recent change",
            **({"shift": shift} if shift else {}),
            "kwh_per_month": round(kwh_month, 1),
            "vnd_per_month": round(vnd) if vnd else None,
        },
        detail=vi(ctx, f"Công tơ tổng · {len(watts)} đêm", f"Main meter · {len(watts)} nights"),
        tier="estimated",
        sources=["meter", "tariff"],
        widgets=[
            StandbyWidget(
                watts=[round(w) for _, w in watts],
                kwh=round(kwh_month, 1),
                vnd=round(vnd) if vnd else None,
            )
        ],
        links=["statistics"],
    )


MAX_PLAN_ACTIONS = 3  # the plan page's limit


async def _advice(ctx: Ctx) -> dict[str, tuple[Any, Any]] | Outcome:
    """Today's device advice by its `device_forecast` id: (device, advice)."""
    try:
        got = await device_forecasts(ctx.session, ctx.home_id, ctx.now)
    except LookupError:
        return Outcome({"error": "the home has no tariff plan"}, "plan")
    return {
        f"{d.device_id}.{a.key}": (d, a) for d in (got.devices if got else []) for a in d.advice
    }


async def propose_plan(ctx: Ctx, actions: list[str]) -> Outcome:
    """Up to three of today's device advice, by `device_forecast` id, for the plan page to start:
    the figures are the advice's own, nothing is saved (the user starts the plan there)."""
    offer = await _advice(ctx)
    if isinstance(offer, Outcome):
        return offer
    picked = [offer[i] for i in dict.fromkeys(actions) if i in offer][:MAX_PLAN_ACTIONS]
    if not picked:
        return Outcome(
            {"error": "none of these is advice now: call device_forecast and pass its advice ids"},
            "plan",
        )
    rows = [
        PlanAction(
            id=f"{d.device_id}.{a.key}",
            key=a.key,
            device=d.name,
            params=a.params,
            kwh=float(a.saved_kwh),
            vnd=float(a.saved_amount),
        )
        for d, a in picked
    ]
    kwh, vnd = round(sum(x.kwh for x in rows), 2), round(sum(x.vnd for x in rows))
    return Outcome(
        data={
            "actions": [x.id for x in rows],
            "unknown": [i for i in actions if i not in offer],
            "saves_kwh_to_cycle_end": kwh,
            "saves_vnd_about": vnd,
            "next": "the user opens the plan page from the card under the answer to start it",
        },
        detail=vi(ctx, "Gợi ý thiết bị · biểu giá", "Device advice · tariff"),
        tier="estimated",
        sources=["nilm", "model", "tariff"],
        widgets=[PlanWidget(actions=rows, kwh=kwh, vnd=vnd)],
    )


# A plan action's label as the plan page stores it (its own words come from the client's locale).
ADVICE = {
    "fewer_runs": ("Chạy ít lần hơn", "Fewer runs"),
    "kettle_fill": ("Chỉ đun lượng nước cần dùng", "Boil only the water you need"),
    "fridge_check": ("Kiểm tra tủ lạnh", "Check the fridge"),
    "heater_setpoint": ("Hạ nhiệt độ bình nóng lạnh", "Lower the heater's setting"),
    "heater_earlier_off": ("Tắt bình nóng lạnh sớm hơn", "Switch the heater off earlier"),
}
NO_PLAN = "no active plan: the user can start one (device_forecast, then propose_plan)"
NO_ALERT = "unknown alert_id; call alerts"


def _plan_view(p: dict[str, Any]) -> dict[str, Any]:
    keep = ("plan_id", "start_on", "end_on", "days_measured", "target_kwh", "target_vnd")
    return {k: p[k] for k in keep}


async def start_plan_tool(ctx: Ctx, actions: list[str]) -> Outcome:
    """Start the user's savings plan today from 1-3 advice ids: every figure is the server's own
    (the advice's kWh and VND, the cycle's model), the model only names the ids."""
    trace = vi(ctx, "Bắt đầu kế hoạch tiết kiệm", "Start a savings plan")
    if ctx.user_id is None:
        return Outcome({"error": "no user"}, trace)
    ids = list(dict.fromkeys(actions))
    if len(ids) > MAX_PLAN_ACTIONS:
        return Outcome({"error": "too_many", "detail": "a plan has 1 to 3 actions"}, trace)
    offer = await _advice(ctx)
    if isinstance(offer, Outcome):
        return Outcome(offer.data, trace)
    unknown = [i for i in ids if i not in offer]
    if not ids or unknown:
        error = "not advice now: call device_forecast and pass its advice ids"
        return Outcome({"error": error, "unknown": unknown}, trace)
    rows = [
        {
            "device_id": d.device_id,
            "key": a.key,
            "label": f"{d.name}: {ADVICE.get(a.key, (a.key, a.key))[ctx.lang != 'vi']}"[:200],
            "kwh": float(a.saved_kwh),
            "amount": float(a.saved_amount),
            "baseline": _f(d.explain.usual_kwh_day) if d.explain else None,
            "watts": None,
        }
        for d, a in (offer[i] for i in ids)
    ]
    try:
        plan = await create_plan(
            ctx.session,
            ctx.user_id,
            ctx.home_id,
            start_on=_today(ctx),
            actions=rows,
            now=ctx.now,
        )
        f = await forecast_bill(ctx.session, ctx.home_id, ctx.now)
    except PlanError as e:
        await ctx.session.rollback()
        return Outcome({"error": e.code, "detail": str(e)}, trace)
    except LookupError:
        await ctx.session.rollback()
        return Outcome({"error": "the home has no tariff plan"}, trace)
    view = _plan_view(progress(plan, _today(ctx)))  # built before the end: a rollback expires it
    # The follow-up alert's threshold: the cycle's bill if the plan saves what it aims to.
    budget = round(float(f.amount) - view["target_vnd"], -3) if f else None
    if ctx.dry_run:
        await ctx.session.rollback()
        data = {"would_start": True, **{k: v for k, v in view.items() if k != "plan_id"}}
    else:
        await ctx.session.commit()
        data = {"started": True, **view, "budget_vnd": budget}
    return Outcome(data, trace, tier="estimated", sources=["nilm", "model", "tariff"])


async def plan_progress(ctx: Ctx) -> Outcome:
    trace = vi(ctx, "Tiến độ kế hoạch tiết kiệm", "Savings plan progress")
    plan = ctx.user_id and await current_plan(ctx.session, ctx.user_id, ctx.home_id)
    if not plan:
        return Outcome({"note": NO_PLAN}, trace)
    p = progress(plan, _today(ctx))
    return Outcome(
        data={**p, "actions": [a["label"] for a in plan.actions]},
        detail=trace,
        tier="estimated",
        sources=["meter", "model"],
        widgets=[
            PlanProgressWidget(
                id=p["plan_id"],
                **{k: p[k] for k in PlanProgressWidget.model_fields if k not in ("kind", "id")},
            )
        ],
    )


async def stop_plan_tool(ctx: Ctx, plan_id: str | None = None) -> Outcome:
    """Stop the user's running plan (only `plan_id` when given). With `ctx.discard` (an undo
    right after start_plan) a plan with no frozen day is deleted: it has nothing to look back on."""
    trace = vi(ctx, "Dừng kế hoạch tiết kiệm", "Stop the savings plan")
    plan = ctx.user_id and await current_plan(ctx.session, ctx.user_id, ctx.home_id)
    if not plan or (plan_id is not None and str(plan.id) != plan_id):
        return Outcome({"error": NO_PLAN}, trace)
    view = _plan_view(progress(plan, _today(ctx)))
    if ctx.dry_run:
        return Outcome({"would_stop": True, **view}, trace)
    # Locked and read again: the hourly freeze may have added a day, the web may have stopped it.
    await ctx.session.refresh(plan, with_for_update=True)
    if plan.status != "active":
        await ctx.session.rollback()
        return Outcome({"error": NO_PLAN}, trace)
    discarded = ctx.discard and not plan.days
    if discarded:
        await ctx.session.delete(plan)
    else:
        plan.status, plan.stopped_at = "stopped", ctx.now  # this row, never a newer plan
    await ctx.session.commit()
    return Outcome({"stopped": True, "discarded": discarded, "plan_id": view["plan_id"]}, trace)


async def alert_feedback(ctx: Ctx, alert_id: str) -> Outcome:
    """The user says an alert was not a problem: alerts of its kind get less eager for the whole
    home (insight `sensitivity`)."""
    trace = vi(ctx, "Ghi nhận cảnh báo không phải bất thường", "Mark an alert as not a problem")
    try:
        aid = uuid.UUID(alert_id)
    except ValueError:
        return Outcome({"error": NO_ALERT}, trace)
    kind = await ctx.session.scalar(
        select(Alert.kind).where(Alert.id == aid, Alert.home_id == ctx.home_id)
    )
    if kind is None or ctx.user_id is None:
        return Outcome({"error": NO_ALERT}, trace)
    if ctx.dry_run:
        return Outcome({"would_record": True, "alert_id": alert_id, "kind": kind}, trace)
    await record_feedback(ctx.session, ctx.home_id, ctx.user_id, aid, "not_anomaly")
    await ctx.session.commit()
    return Outcome({"recorded": True, "alert_id": alert_id, "kind": kind}, trace)


T2S_CHAT = "/api/v1/text2sql/chat"
t2s_transport = None  # tests put a MockTransport here, then call reset_text2sql()
_t2s: ServiceClient | None = None


def reset_text2sql() -> None:
    global _t2s
    _t2s = None


def _text2sql() -> ServiceClient:
    """One client for the whole process, so its breaker remembers failures between calls."""
    global _t2s
    if _t2s is None:
        _t2s = ServiceClient(
            "text2sql",
            outbound.base_url("text2sql"),
            total_s=120,
            retries=0,  # the model call costs money and is not idempotent
            transport=t2s_transport,
        )
    return _t2s


WATCH_METRICS = (
    "bill_vnd",
    "bill_kwh",
    "forecast_vnd",
    "today_kwh",
    "power_w",
    "device_kwh_today",
    "custom",
    "device_on",
    "device_off",
    "device_run_min",
    "device_power_w",
)


async def _one_number_sql(ctx: Ctx, question: str) -> tuple[str | None, str | None]:
    """(SQL, None) of the last query text2sql ran cleanly for `question`, or (None, why)."""
    if not settings.text2sql_connection_id:
        return None, "custom watches are not configured"
    try:
        claim = claims.sign(ctx.home_id, ctx.detail, settings.text2sql_service_key)
    except claims.ClaimError:
        return None, "custom watches are not configured"
    await ctx.session.commit()  # no open transaction while text2sql works
    headers = (
        {"X-Service-Key": settings.text2sql_service_key} if settings.text2sql_service_key else {}
    )
    body = {
        "connection_id": settings.text2sql_connection_id,
        "question": f"{question[:400]} (một con số duy nhất, một dòng)",
        "claim": claim,
    }
    await outbound.record("openrouter", "wappi", ["question", "home numbers"], ctx.detail)
    try:
        res = await _text2sql().request("POST", T2S_CHAT, json=body, headers=headers)
    except AppError as e:  # 503 down or breaker open, 504 slow: no query, the watch is refused
        return None, "text2sql is slow" if e.status_code == 504 else "text2sql is unreachable"
    if res.status_code != 200:
        return None, f"text2sql answered {res.status_code}"
    out = res.json()
    if out.get("clarification_question"):
        return None, f"needs clarification: {out['clarification_question']}"
    steps = [st for a in out.get("answers", []) for st in a.get("steps", [])]
    last = next((st for st in reversed(steps) if st.get("sql") and not st.get("error")), None)
    return (last["sql"], None) if last else (None, "text2sql found no query for it")


async def _device_names(ctx: Ctx) -> dict[uuid.UUID, str]:
    rows = await ctx.session.execute(
        select(Device.id, Device.name).where(Device.home_id == ctx.home_id)
    )
    return dict(rows.tuples().all())


def _watch_view(ctx: Ctx, w, names: dict[uuid.UUID, str]) -> dict[str, Any]:
    """A watch as the model and Wappi's confirm card read it; `names`: the home's devices."""
    return {
        "watch_id": str(w.id),
        "label": w.label,
        "device": names.get(w.device_id),  # the stored name, never the model's words for it
        "condition": f"{'>' if w.op == 'gt' else '<'} {_f(w.threshold, 3)} {w.unit}".strip(),
        "value_last_checked": _f(w.last_value, 3),
        "status": w.status,
        "checks_every_minutes": w.every_s // 60,
        # The last day watched: an end at local midnight belongs to the day before.
        "last_day": str((w.ends_at - timedelta(microseconds=1)).astimezone(ICT).date()),
        "repeat": w.repeat,  # again each day/cycle/run, or once then done
    }


async def create_watch_tool(
    ctx: Ctx,
    metric: str,
    op: str,
    threshold: float,
    label: str,
    device: str | None = None,
    question: str | None = None,
    unit: str | None = None,
    ends_on: str | None = None,
    repeat: bool = True,
) -> Outcome:
    trace = vi(ctx, "Đặt cảnh báo theo yêu cầu", "Set a requested alert")
    if ctx.user_id is None:
        return Outcome({"error": "no user to notify"}, trace)
    try:
        end = date.fromisoformat(ends_on) if ends_on else None
    except ValueError:
        return Outcome({"error": "ends_on must be YYYY-MM-DD"}, trace)
    device_id, sql = None, None
    if metric.startswith("device_"):
        rows = (
            await ctx.session.execute(
                select(Device.id, Device.name).where(Device.home_id == ctx.home_id)
            )
        ).all()
        hits = [r for r in rows if (device or "").strip().lower() in r.name.lower()]
        if not device or len(hits) != 1:
            return Outcome(
                {"error": "name exactly one device", "devices": [r.name for r in rows]}, trace
            )
        device_id = hits[0].id
    if metric == "custom":
        if not question:
            return Outcome({"error": "a custom watch needs its question"}, trace)
        ctx.report(vi(ctx, "Dựng truy vấn theo dõi", "Build the watch query"), question[:120])
        sql = ctx.sql
        if sql is None:
            sql, why = await _one_number_sql(ctx, question)
        if sql is None:
            return Outcome({"error": why}, trace)
    try:
        w, value = await create_watch(
            ctx.session,
            ctx.user_id,
            ctx.home_id,
            metric="sql" if metric == "custom" else metric,
            op=op,
            threshold=float(threshold),
            label=label,
            now=ctx.now,
            utterance=ctx.question,
            unit=unit,
            device_id=device_id,
            sql=sql,
            ends_on=end,
            repeat=repeat,
        )
    except WatchError as e:
        await ctx.session.rollback()
        return Outcome({"error": e.code, "detail": str(e), "value_now": _f(e.value, 3)}, trace)
    except Exception:  # a custom query that does not run (syntax, permissions, timeout)
        log.warning("watch query failed", exc_info=True)
        await ctx.session.rollback()
        return Outcome({"error": "the query for this watch does not run; rephrase it"}, trace)
    out = Outcome(
        data={
            ("would_save" if ctx.dry_run else "saved"): True,
            **_watch_view(ctx, w, {device_id: hits[0].name} if device_id else {}),
            "value_now": _f(value, 3),
        },
        detail=trace,
        widgets=[
            WatchWidget(
                id=str(w.id),
                label=w.label,
                op=w.op,
                threshold=float(w.threshold),
                unit=w.unit,
                value=_f(value, 3),
                ends_at=w.ends_at,
            )
        ],
        tier="estimated"
        if metric in ("device_kwh_today", "forecast_vnd", "custom")
        else "measured",
        sources=["tariff", "meter"] if metric in ("bill_vnd", "forecast_vnd") else ["meter"],
        sql=sql,
    )
    # Built before the end: a rollback expires the row.
    if ctx.dry_run:
        await ctx.session.rollback()
    else:
        await ctx.session.commit()  # the reply says it is saved
    return out


async def list_watches_tool(ctx: Ctx) -> Outcome:
    if ctx.user_id is None:
        return Outcome({"error": "no user"}, "tb_watch")
    ws = await list_watches(ctx.session, ctx.user_id, ctx.home_id)
    names = await _device_names(ctx)
    return Outcome(
        data={"watches": [_watch_view(ctx, w, names) for w in ws[:20]]},
        detail=vi(ctx, "Các cảnh báo bạn đã đặt", "Alerts you set"),
    )


async def cancel_watch_tool(ctx: Ctx, watch_id: str) -> Outcome:
    trace = vi(ctx, "Huỷ cảnh báo", "Cancel an alert")
    try:
        wid = uuid.UUID(watch_id)
    except ValueError:
        return Outcome({"error": "unknown watch_id; call list_watches"}, trace)
    if ctx.dry_run and ctx.user_id is not None:
        w = await ctx.session.scalar(
            select(Watch).where(
                Watch.id == wid, Watch.user_id == ctx.user_id, Watch.home_id == ctx.home_id
            )
        )
        if w is not None:
            view = _watch_view(ctx, w, await _device_names(ctx))
            return Outcome({"would_cancel": True, **view}, trace)
    elif ctx.user_id is not None and await cancel_watch(ctx.session, ctx.user_id, ctx.home_id, wid):
        await ctx.session.commit()
        return Outcome({"cancelled": True, "watch_id": watch_id}, trace)
    return Outcome({"error": "unknown watch_id; call list_watches"}, trace)


def fn_spec(name: str, description: str, properties: dict | None = None, required=()) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties or {},
                "required": list(required),
                "additionalProperties": False,
            },
        },
    }


Tool = Callable[..., Awaitable[Outcome]]
TOOLS: dict[str, tuple[Tool, dict]] = {
    "devices_breakdown": (
        devices_breakdown,
        fn_spec(
            "devices_breakdown",
            "kWh per device over the last N days (NILM estimates from the main meter).",
            {"days": {"type": "integer", "minimum": 1, "maximum": 90}},
        ),
    ),
    "current_bill": (
        bill_now,
        fn_spec("current_bill", "The running billing cycle so far: kWh, VND, tiers, today."),
    ),
    "bill_forecast": (
        bill_forecast,
        fn_spec(
            "bill_forecast", "The bill at the end of this cycle and when the next tier starts."
        ),
    ),
    "bill_history": (bills_past, fn_spec("bill_history", "Ended cycles' bills.")),
    "device_forecast": (
        device_forecast,
        fn_spec(
            "device_forecast",
            "Each device's (or one device's) kWh and VND for the next 7 days and to the cycle's "
            "end, its range, what drives it, how certain it is (tried on past days) and priced "
            "advice to use it better.",
            {"device": {"type": "string", "description": "part of the device's name"}},
        ),
    ),
    "explain_usage": (
        explain_usage,
        fn_spec(
            "explain_usage",
            "Why usage was high or low: actual vs the model's expectation and the change from "
            "the previous period split by weather, calendar, routine and trend; `away` lists the "
            "days the home stood empty (standby only) in either period.",
            {"period": {"type": "string", "enum": ["today", "week", "cycle"]}},
            ["period"],
        ),
    ),
    "compare_periods": (
        compare_periods,
        fn_spec(
            "compare_periods",
            "Daily kWh of this week (last 7 days) or this billing cycle against the previous one; "
            "`away` lists the days the home stood empty (standby only) in either period.",
            {"period": {"type": "string", "enum": ["week", "cycle"]}},
            ["period"],
        ),
    ),
    "weather": (
        weather,
        fn_spec("weather", "Weather now and the next 24 h at the home's province."),
    ),
    "cohort": (cohort, fn_spec("cohort", "This home's last 30 days against similar homes.")),
    "alerts": (alerts, fn_spec("alerts", "Open alerts: devices running long, standby, tiers.")),
    "standby": (
        standby,
        fn_spec(
            "standby",
            "Always-on power: the lowest night-time load per night, its kWh and VND per month.",
            {"nights": {"type": "integer", "minimum": 3, "maximum": 30}},
        ),
    ),
    "propose_plan": (
        propose_plan,
        fn_spec(
            "propose_plan",
            "A savings plan the user can start on the plan page: 1-3 advice ids from "
            "device_forecast (its `advice[].id`), the ones that save the most or that the user "
            "asked about.",
            {
                "actions": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 3,
                    "items": {"type": "string"},
                },
            },
            ["actions"],
        ),
    ),
    "plan_progress": (
        plan_progress,
        fn_spec(
            "plan_progress",
            "The user's running savings plan so far: kWh and VND saved against the model's "
            "expectation, its noise band, the verdict and the days left.",
        ),
    ),
    "start_plan": (
        start_plan_tool,
        fn_spec(
            "start_plan",
            "Start a savings plan today from 1-3 advice ids of device_forecast (the ones "
            "propose_plan showed). The user confirms it on a card.",
            {
                "actions": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 3,
                    "items": {"type": "string"},
                },
            },
            ["actions"],
        ),
    ),
    "stop_plan": (
        stop_plan_tool,
        fn_spec(
            "stop_plan",
            "Stop the user's running savings plan when they ask. The user confirms it on a card.",
            {
                "plan_id": {
                    "type": "string",
                    "description": "from plan_progress; omit for the running plan",
                }
            },
        ),
    ),
    "alert_feedback": (
        alert_feedback,
        fn_spec(
            "alert_feedback",
            "The user says an alert was not a problem (its alert_id from alerts): alerts of "
            "that kind become less sensitive for the whole home. The user confirms it on a card.",
            {"alert_id": {"type": "string"}},
            ["alert_id"],
        ),
    ),
    "create_watch": (
        create_watch_tool,
        fn_spec(
            "create_watch",
            "Save an alert the user asks for ('tell me when this month's bill passes 1 million'): "
            "the system checks it on its own and notifies the user when it crosses: by default "
            "again each day, billing cycle or device run (repeat=false only when the user wants "
            "to be told just once). "
            "metric: bill_vnd / bill_kwh = the running billing cycle so far (what 'this month' "
            "means for the bill), forecast_vnd = the cycle's bill at its end, today_kwh, power_w "
            "= power right now, device_kwh_today (+ device name), per device run (+ device name): "
            "device_on / device_off (each time it turns on / off; threshold 0), device_run_min "
            "(a run longer than threshold minutes), device_power_w (a run above threshold W), "
            "custom (+ question: a "
            "precise question about this home's data whose answer is ONE number). threshold in "
            "the metric's unit (VND, kWh, W); 1 triệu = 1000000. ends_on only if the user names "
            "an end. If the threshold is missing, ask the user instead of calling this. "
            "Afterwards say in one sentence what you will watch, the threshold, the value now "
            "and the last day watched.",
            {
                "metric": {"type": "string", "enum": list(WATCH_METRICS)},
                "op": {"type": "string", "enum": ["gt", "lt"]},
                "threshold": {"type": "number"},
                "label": {
                    "type": "string",
                    "maxLength": 80,
                    "description": "only what is measured, short, in the user's language, "
                    "without the condition: 'Tiền điện tháng này', not '... vượt 1 triệu'",
                },
                "device": {"type": "string"},
                "question": {"type": "string", "maxLength": 400},
                "unit": {"type": "string", "description": "custom only: the number's unit"},
                "ends_on": {"type": "string", "description": "YYYY-MM-DD, last day watched"},
                "repeat": {"type": "boolean", "description": "default true"},
            },
            ["metric", "op", "threshold", "label"],
        ),
    ),
    "list_watches": (
        list_watches_tool,
        fn_spec("list_watches", "The alerts the user asked to be watched, active first."),
    ),
    "cancel_watch": (
        cancel_watch_tool,
        fn_spec(
            "cancel_watch",
            "Stop watching one alert the user set (its watch_id from list_watches).",
            {"watch_id": {"type": "string"}},
            ["watch_id"],
        ),
    ),
}


# Tools that write (watches, plans, alert feedback): never for a read-only demo viewer.
WRITES = {"create_watch", "cancel_watch", "start_plan", "stop_plan", "alert_feedback"}


async def run_tool(
    ctx: Ctx, name: str, args: dict[str, Any], tools: dict[str, tuple[Tool, dict]] | None = None
) -> tuple[Outcome, bool, int]:
    """(outcome, ok, ms). A bad call or a failing tool gives the model an error, not the user a
    500; the failure is logged."""
    if ctx.read_only and name in WRITES:
        error = "this is a read-only demo home: say alerts cannot be saved here"
        return Outcome({"error": error}, name), False, 0
    started = time.monotonic()
    fn = (TOOLS if tools is None else tools).get(name, (None,))[0]
    try:
        if fn is None:
            raise TypeError(f"no tool {name}")
        inspect.signature(fn).bind(ctx, **args)
    except TypeError as e:  # the model named a tool or arguments that do not exist
        return Outcome({"error": f"invalid call: {e}"}, name), False, 0
    try:
        outcome = await fn(ctx, **args)
    except Exception:
        log.exception("copilot tool %s failed", name)
        await ctx.session.rollback()
        outcome = Outcome({"error": "this tool failed; answer without it"}, name)
    ok = not (isinstance(outcome.data, dict) and "error" in outcome.data)
    return outcome, ok, int((time.monotonic() - started) * 1000)
