"""Away detection: the pure rule over synthetic hourly series.

Spec: docs/work/2026-12-18-away-detection/spec.md.
"""

from datetime import UTC, date, datetime, timedelta

import numpy as np
import pandas as pd

from app.modules.energy.services.away import find_away, whole_days

T0 = datetime(2026, 11, 1, 17, tzinfo=UTC)  # 2/11 00:00 local (UTC+7); day k is 2/11 + k
TZ = "Asia/Ho_Chi_Minh"


def day_profile(seed: int) -> list[tuple[float, float, float]]:
    """One occupied local day: a 150 W night, mornings and evenings with appliances."""
    rng = np.random.default_rng(seed)
    out = []
    for h in range(24):
        if h < 6:
            avg, mx = 150 + rng.uniform(-10, 10), 230.0
        elif h in (6, 7, 18, 19, 20, 21):
            avg, mx = 900 + rng.uniform(0, 400), 3500.0
        else:
            avg, mx = 450 + rng.uniform(0, 150), 1800.0
        out.append((avg, avg * 0.4, mx))
    return out


def away_hour(h: int) -> tuple[float, float, float]:
    """Only the fridge: about 80 W, a cycle every few hours, a defrost once a day."""
    avg = 80.0 + (60.0 if h % 4 == 0 else 0.0)
    return avg, 75.0, 880.0 if h == 4 else 180.0


def frame(days: int, away: set[int] = frozenset(), hours=None) -> pd.DataFrame:
    rows = []
    for d in range(days):
        prof = day_profile(d)
        for h in range(24):
            rows.append(away_hour(h) if d in away else prof[h])
    idx = pd.date_range(T0, periods=len(rows), freq="h")
    f = pd.DataFrame(rows, index=idx, columns=["avg_w", "min_w", "max_w"])
    if hours:
        for ts, row in hours.items():
            f.loc[ts] = row
    return f


def test_a_normal_home_has_no_away_period():
    assert find_away(frame(28)) == []


def test_two_empty_days_are_one_away_period():
    got = find_away(frame(28, away={20, 21}))
    assert len(got) == 1
    a = got[0]
    # the run starts at the last occupied evening's quiet night and ends with the next quiet night
    assert a.start <= T0 + timedelta(days=20, hours=1) and a.end >= T0 + timedelta(days=22)
    assert a.end - a.start <= timedelta(days=2, hours=14)
    assert 0.5 < a.confidence <= 1


def test_a_home_flat_all_the_time_is_never_away():
    f = frame(28)
    f[:] = (300.0, 290.0, 320.0)  # always-on loads, nothing else
    f["avg_w"] += np.random.default_rng(1).uniform(-5, 5, len(f))
    assert find_away(f) == []
    f.loc[T0 + timedelta(days=14, hours=19), ["avg_w", "max_w"]] = (900.0, 2500.0)  # one evening
    assert find_away(f) == []  # the flat fortnight after it is no trip either


def test_a_run_is_found_the_same_whatever_span_was_read():
    f = frame(70, away={60, 61})
    (whole,) = find_away(f)
    (tail,) = find_away(f[f.index >= whole.start - timedelta(days=28)])
    assert whole == tail


def test_a_short_night_dip_is_not_away():
    f = frame(28)
    night = T0 + timedelta(days=10)
    f.loc[night : night + timedelta(hours=10), ["avg_w", "min_w", "max_w"]] = (80.0, 75.0, 180.0)
    assert find_away(f) == []


def test_a_new_home_has_no_away_period():
    assert find_away(frame(5, away={2, 3})) == []
    assert find_away(frame(0)) == []


def test_a_held_reading_is_a_gap_not_quiet():
    f = frame(28)
    lo = T0 + timedelta(days=12, hours=12)
    f.loc[lo : lo + timedelta(hours=40), ["avg_w", "min_w", "max_w"]] = (80.0, 80.0, 80.0)
    assert find_away(f) == []


def test_a_missing_hour_splits_the_run():
    f = frame(28, away={20, 21})
    f.loc[T0 + timedelta(days=21, hours=3), :] = np.nan  # near its middle: two runs over 24 h
    a, b = find_away(f)
    assert a.end == T0 + timedelta(days=21, hours=3) == b.start - timedelta(hours=1)


def test_appliance_cycles_break_the_run():
    f = frame(28, away={20, 21})
    for h in (12, 24, 36):  # a kettle every 12 hours: someone is home
        f.loc[T0 + timedelta(days=20, hours=h), ["avg_w", "max_w"]] = (120.0, 2200.0)
    assert find_away(f) == []


def test_edges_are_trimmed_to_quiet_hours():
    f = frame(28, away={20, 21})
    (a,) = find_away(f)
    assert f.loc[a.start, "avg_w"] < 300  # the first hour is itself quiet
    assert f.loc[a.end - timedelta(hours=1), "avg_w"] < 300


def test_an_ongoing_away_is_reported_after_a_day():
    f = frame(28, away={26, 27})
    (a,) = find_away(f)
    assert a.end == f.index[-1] + timedelta(hours=1)
    assert find_away(frame(28, away={27}).iloc[:-6]) == []  # 18 quiet hours: not yet


def test_whole_days_keeps_days_with_18_away_hours_and_merges_them():
    f = frame(28, away={20, 21})
    runs = find_away(f)
    (day,) = whole_days(runs, TZ, today=date(2026, 12, 18))
    assert (day.start, day.end) == (T0 + timedelta(days=20), T0 + timedelta(days=22))
    assert day.confidence == max(r.confidence for r in runs)
    # 23/11 (day 21) is still running: only 22/11 counts
    (day,) = whole_days(runs, TZ, today=date(2026, 11, 23))
    assert (day.start, day.end) == (T0 + timedelta(days=20), T0 + timedelta(days=21))
    # the run's last morning (6 quiet hours of 24/11) is under 18 h: not a day
    assert whole_days(runs, TZ, today=date(2026, 11, 30))[0].end == T0 + timedelta(days=22)


def test_a_long_trip_does_not_hide_the_next_one():
    f = frame(50, away=set(range(20, 36)) | {38, 39, 40})  # 16 days away, 2 home, 3 away
    first, second = find_away(f)
    assert second.start >= T0 + timedelta(days=37) and second.end >= T0 + timedelta(days=41)
