"""Sense-style cluster-first NILM on a 15-second aggregate grid.

Separates Always On baseload, extracts two-scale ramp-tolerant events, clusters recurring
loads per home with DBSCAN (unlabeled), classifies discovered clusters using a fleet model
trained on pooled REFIT homes, and abstains to Other when cluster confidence is below
validation-calibrated thresholds.

Run from the repo root: python -m scripts.nilm_sense --output <result.json>.
Offline research script: never opens a database or registers models.
"""

import argparse
import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

LABELS = ("Kettle", "Microwave", "Fridge", "Washing Machine", "Dishwasher")
FIT = (1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 15, 16, 17)
VALIDATE = (7, 18, 20)
TEST = (8, 19, 21)

# Exact REFIT appliance channel mapping from dataset/MetaData_Tables.xlsx.
CHANNELS: dict[int, dict[str, str | tuple[str, ...]]] = {
    1: {
        "Fridge": ("Appliance1", "Appliance2", "Appliance3"),
        "Washing Machine": "Appliance5",
        "Dishwasher": "Appliance6",
    },
    2: {
        "Fridge": "Appliance1",
        "Washing Machine": "Appliance2",
        "Dishwasher": "Appliance3",
        "Microwave": "Appliance5",
        "Kettle": "Appliance8",
    },
    3: {
        "Fridge": ("Appliance2", "Appliance3"),
        "Dishwasher": "Appliance5",
        "Washing Machine": "Appliance6",
        "Microwave": "Appliance8",
        "Kettle": "Appliance9",
    },
    4: {
        "Fridge": ("Appliance1", "Appliance2", "Appliance3"),
        "Washing Machine": ("Appliance4", "Appliance5"),
        "Microwave": "Appliance8",
        "Kettle": "Appliance9",
    },
    5: {
        "Fridge": "Appliance1",
        "Washing Machine": "Appliance3",
        "Dishwasher": "Appliance4",
        "Microwave": "Appliance7",
        "Kettle": "Appliance8",
    },
    6: {
        "Fridge": "Appliance1",
        "Washing Machine": "Appliance2",
        "Dishwasher": "Appliance3",
        "Microwave": "Appliance6",
        "Kettle": "Appliance7",
    },
    7: {
        "Fridge": ("Appliance1", "Appliance2", "Appliance3"),
        "Washing Machine": "Appliance5",
        "Dishwasher": "Appliance6",
        "Kettle": "Appliance9",
    },
    8: {
        "Fridge": ("Appliance1", "Appliance2"),
        "Washing Machine": "Appliance4",
        "Microwave": "Appliance8",
        "Kettle": "Appliance9",
    },
    9: {
        "Fridge": "Appliance1",
        "Washing Machine": "Appliance3",
        "Dishwasher": "Appliance4",
        "Microwave": "Appliance6",
        "Kettle": "Appliance7",
    },
    10: {
        "Fridge": ("Appliance3", "Appliance4"),
        "Washing Machine": "Appliance5",
        "Dishwasher": "Appliance6",
        "Microwave": "Appliance8",
    },
    11: {
        "Fridge": "Appliance2",
        "Washing Machine": "Appliance3",
        "Dishwasher": "Appliance4",
        "Microwave": "Appliance6",
        "Kettle": "Appliance7",
    },
    12: {"Fridge": "Appliance1", "Microwave": "Appliance5", "Kettle": "Appliance6"},
    13: {
        "Fridge": "Appliance2",
        "Washing Machine": "Appliance3",
        "Dishwasher": "Appliance4",
        "Microwave": ("Appliance7", "Appliance8"),
        "Kettle": "Appliance9",
    },
    15: {
        "Fridge": "Appliance1",
        "Washing Machine": "Appliance3",
        "Dishwasher": "Appliance4",
        "Microwave": "Appliance7",
    },
    16: {
        "Fridge": ("Appliance1", "Appliance2"),
        "Washing Machine": "Appliance5",
        "Dishwasher": "Appliance6",
    },
    17: {
        "Fridge": ("Appliance1", "Appliance2"),
        "Washing Machine": "Appliance4",
        "Microwave": "Appliance7",
        "Kettle": "Appliance8",
    },
    18: {
        "Fridge": ("Appliance1", "Appliance2", "Appliance3"),
        "Washing Machine": "Appliance5",
        "Dishwasher": "Appliance6",
        "Microwave": "Appliance9",
    },
    19: {
        "Fridge": "Appliance1",
        "Washing Machine": "Appliance2",
        "Microwave": "Appliance4",
        "Kettle": "Appliance5",
    },
    20: {
        "Fridge": ("Appliance1", "Appliance2"),
        "Washing Machine": "Appliance4",
        "Dishwasher": "Appliance5",
        "Microwave": "Appliance8",
        "Kettle": "Appliance9",
    },
    21: {
        "Fridge": "Appliance1",
        "Washing Machine": "Appliance3",
        "Dishwasher": "Appliance4",
        "Kettle": "Appliance7",
    },
}

MIN_ON = {
    "Kettle": 1000.0,
    "Microwave": 400.0,
    "Fridge": 40.0,
    "Washing Machine": 300.0,
    "Dishwasher": 300.0,
}
FALLBACK_LABEL_MAP = {"WashMach": "Washing Machine", "Dishwash": "Dishwasher"}
STEP_SECONDS = 15
MIN_CLUSTER_EVENTS = 3
MIN_VAL_CLUSTER_PRECISION = 0.80


@dataclass(frozen=True)
class Event:
    start: int
    end: int
    ts_start: int
    scale: str
    watts: float
    duration: int
    up: float
    down: float
    flatness: float


@dataclass(frozen=True)
class Cluster:
    scale: str
    power_med: float
    dur_med: float
    count: int
    features: tuple[float, ...]
    events: tuple[Event, ...]
    bursty: bool = False


def always_on(watts: np.ndarray, window_bins: int = 11_520) -> np.ndarray:
    """Estimate Always On baseload as a centered rolling 5th percentile, preserving NaNs."""
    s = pd.Series(np.asarray(watts, dtype=np.float64))
    min_periods = max(4, min(window_bins, window_bins // 12))
    q = s.rolling(window_bins, min_periods=min_periods, center=True).quantile(0.05).to_numpy()
    finite = np.isfinite(watts) & np.isfinite(q)
    out = np.full(len(watts), np.nan, dtype=np.float64)
    out[finite] = np.clip(q[finite], 0.0, np.clip(watts[finite], 0.0, None))
    return out


def extract_events(watts: np.ndarray, timestamps_s: np.ndarray) -> list[Event]:
    """Extract ramp-tolerant rise/return events at high (>=350 W) and low (50-350 W) scales."""
    n = len(watts)
    if n < 6:
        return []
    finite = np.isfinite(watts)
    next_gap = np.minimum.accumulate(np.where(finite, n, np.arange(n))[::-1])[::-1]

    pre = 0.5 * (watts[:-2] + watts[1:-1])
    pre_diff = np.abs(watts[1:-1] - watts[:-2])
    up1 = watts[2:] - pre
    up2 = np.empty_like(up1)
    up2[:-1] = watts[3:] - pre[:-1]
    up2[-1] = np.nan

    # Trigger when 2-bin rise >= 50 W, pre-baseline is stable, and bin t participates in the rise.
    trig = (
        np.isfinite(pre)
        & np.isfinite(up1)
        & np.isfinite(up2)
        & (up2 >= 50.0)
        & (up1 >= 0.25 * up2)
        & (pre_diff <= np.maximum(30.0, 0.20 * up2))
    )
    candidates = np.flatnonzero(trig) + 2

    out: list[Event] = []
    last_start = -10
    for start in candidates:
        if start <= last_start + 1:
            continue
        p0 = float(0.5 * (watts[start - 2] + watts[start - 1]))
        up = float(watts[start + 1] - p0)
        high = up >= 350.0
        min_dur, max_dur = (2, 180) if high else (16, 240)
        stop = min(start + max_dur + 1, int(next_gap[start]), n)
        if stop <= start + min_dur:
            continue

        endings = np.arange(start + min_dur, stop)
        ret_tol = max(120.0, 0.28 * up) if high else max(25.0, 0.30 * up)
        drop = watts[endings - 2] - watts[endings]
        ret_err = np.abs(watts[endings] - p0)
        close = (drop >= 0.65 * up) & (ret_err <= ret_tol)
        if not close.any():
            continue

        # Take the earliest valid return so consecutive cycles are not merged into one.
        end = int(endings[np.flatnonzero(close)[0]])
        body = watts[start + 1 : end - 1] - p0 if end - start > 3 else watts[start:end] - p0
        level = float(np.median(body))
        if (high and level < 300.0) or (not high and not (45.0 <= level < 350.0)):
            continue
        spread = float(np.median(np.abs(body - level)))
        flatness = spread / max(level, 1.0)
        if flatness > (0.28 if high else 0.32):
            continue

        down = float(watts[end - 2] - watts[end])
        out.append(
            Event(
                start=int(start),
                end=end,
                ts_start=int(timestamps_s[start]),
                scale="high" if high else "low",
                watts=level,
                duration=end - int(start),
                up=up,
                down=max(down, 1.0),
                flatness=flatness,
            )
        )
        last_start = int(start)
    return out


def _disjoint_events(events: list[Event]) -> list[Event]:
    if not events:
        return []
    used = np.zeros(max(ev.end for ev in events), dtype=bool)
    kept: list[Event] = []
    for ev in sorted(events, key=lambda e: (-e.watts, e.flatness, e.start)):
        if not used[ev.start : ev.end].any():
            used[ev.start : ev.end] = True
            kept.append(ev)
    return sorted(kept, key=lambda e: e.start)


def _dbscan_2d(
    pts: np.ndarray, eps: float = 1.0, min_samples: int = MIN_CLUSTER_EVENTS
) -> list[list[int]]:
    n = len(pts)
    if n < min_samples:
        return []
    dx = pts[:, 0:1] - pts[:, 0:1].T
    dy = pts[:, 1:2] - pts[:, 1:2].T
    adj = (dx * dx + dy * dy) <= eps * eps
    deg = adj.sum(axis=1)
    core = deg >= min_samples
    visited = np.zeros(n, dtype=bool)
    clusters: list[list[int]] = []
    for i in range(n):
        if visited[i] or not core[i]:
            continue
        queue = [i]
        visited[i] = True
        members: list[int] = []
        while queue:
            u = queue.pop()
            members.append(u)
            if core[u]:
                for v in np.flatnonzero(adj[u]):
                    if not visited[v]:
                        visited[v] = True
                        queue.append(int(v))
        if len(members) >= min_samples:
            clusters.append(sorted(members))
    return clusters


def _cluster_features(scale: str, members: list[Event], span_days: float) -> tuple[float, ...]:
    powers = np.array([e.watts for e in members], dtype=np.float64)
    durs = np.array([e.duration for e in members], dtype=np.float64)
    flats = np.array([e.flatness for e in members], dtype=np.float64)
    ratios = np.array([e.up / max(e.down, 1.0) for e in members], dtype=np.float64)
    ts = np.sort(np.array([e.ts_start for e in members], dtype=np.int64))
    gaps_min = np.diff(ts) / 60.0 if len(ts) >= 2 else np.array([1440.0])

    power_med = float(np.median(powers))
    power_iqr = float(np.percentile(powers, 75) - np.percentile(powers, 25))
    dur_med = float(np.median(durs))
    dur_iqr = float(np.percentile(durs, 75) - np.percentile(durs, 25))
    energy_wh_med = float(np.median(powers * durs * STEP_SECONDS / 3600.0))

    hours = (ts // 3600) % 24
    night_frac = float(np.mean((hours >= 0) & (hours < 5)))
    morning_frac = float(np.mean((hours >= 6) & (hours < 10)))
    evening_frac = float(np.mean((hours >= 17) & (hours < 22)))
    burst_frac = float(np.mean(gaps_min < 15.0))

    return (
        1.0 if scale == "high" else 0.0,
        power_med,
        power_iqr / max(power_med, 1.0),
        dur_med,
        dur_iqr / max(dur_med, 1.0),
        float(np.median(flats)),
        energy_wh_med,
        float(np.median(ratios)),
        len(members) / max(span_days, 1.0),
        float(np.median(gaps_min)),
        float(np.percentile(gaps_min, 25)),
        burst_frac,
        night_frac,
        morning_frac,
        evening_frac,
    )


def _is_bursty(events: list[Event]) -> list[bool]:
    """Flag events within 12 min of another same-scale event of similar power (Â±25%)."""
    n = len(events)
    flags = [False] * n
    for i, a in enumerate(events):
        for j in range(i + 1, n):
            b = events[j]
            if b.ts_start - a.ts_start > 720:
                break
            if abs(a.watts - b.watts) <= 0.25 * min(a.watts, b.watts):
                flags[i] = True
                flags[j] = True
    return flags


def cluster_events(events: list[Event], span_days: float) -> list[Cluster]:
    """Discover recurring candidate devices on one home from unlabeled aggregate events."""
    out: list[Cluster] = []
    for scale in ("high", "low"):
        subset = _disjoint_events([e for e in events if e.scale == scale])
        if len(subset) < MIN_CLUSTER_EVENTS:
            continue
        w_scale, d_scale = (0.05, 0.35) if scale == "high" else (0.07, 0.35)
        flags = _is_bursty(subset) if scale == "high" else [False] * len(subset)
        for bursty in (False, True):
            group = [ev for ev, flag in zip(subset, flags, strict=True) if flag == bursty]
            if len(group) < MIN_CLUSTER_EVENTS:
                continue
            min_samples = max(MIN_CLUSTER_EVENTS, min(8, len(group) // 40))
            pts = np.array(
                [
                    [
                        math.log(max(e.watts, 1.0)) / w_scale,
                        math.log(max(e.duration, 1)) / d_scale,
                    ]
                    for e in group
                ],
                dtype=np.float64,
            )
            for idxs in _dbscan_2d(pts, eps=1.0, min_samples=min_samples):
                members = sorted((group[i] for i in idxs), key=lambda e: e.start)
                feats = _cluster_features(scale, members, span_days)
                out.append(
                    Cluster(
                        scale=scale,
                        power_med=feats[1],
                        dur_med=feats[3],
                        count=len(members),
                        features=feats,
                        events=tuple(members),
                        bursty=bursty,
                    )
                )
    return out


def match_cluster(event: Event, cluster: Cluster) -> bool:
    """Symmetric power + duration match between an observed event and a home's cluster."""
    if event.scale != cluster.scale:
        return False
    w_tol = 0.18 if event.scale == "high" else 0.22
    d_tol = 0.50 if event.scale == "high" else 0.55
    min_w = min(event.watts, cluster.power_med)
    min_d = min(float(event.duration), cluster.dur_med)
    return abs(event.watts - cluster.power_med) <= max(
        80.0 if event.scale == "high" else 20.0, w_tol * min_w
    ) and abs(event.duration - cluster.dur_med) <= max(3.0, d_tol * min_d)


def match_events(
    events: list[Event], labeled: list[tuple[str | None, Cluster, float]]
) -> list[tuple[str, Event, float]]:
    accepted = []
    for scale in ("high", "low"):
        subset = _disjoint_events([ev for ev in events if ev.scale == scale])
        flags = _is_bursty(subset) if scale == "high" else [False] * len(subset)
        for event, bursty in zip(subset, flags, strict=True):
            matches = [
                (label, conf)
                for label, cluster, conf in labeled
                if bursty == cluster.bursty and match_cluster(event, cluster)
            ]
            if matches:
                label, confidence = max(matches, key=lambda match: match[1])
                if label is not None and all(other == label for other, _ in matches):
                    accepted.append((label, event, confidence))
    return accepted


def cluster_truth(cluster: Cluster, samples: dict[str, np.ndarray | None]) -> str:
    """Label a training/validation cluster from metered plugs; ambiguous clusters become Unknown."""
    votes = {label: 0 for label in LABELS}
    valid = 0
    for ev in cluster.events:
        start, end = max(0, ev.start - 2), ev.end + 2
        if any(
            sig is not None and (end > len(sig) or not np.isfinite(sig[start:end]).all())
            for sig in samples.values()
        ):
            continue
        valid += 1
        for label, sig in samples.items():
            if sig is None:
                continue
            before = float(np.min(sig[start : ev.start]))
            after = float(np.min(sig[ev.end : end]))
            power = float(np.median(sig[ev.start : ev.end])) - max(before, after)
            if power >= MIN_ON[label] and 0.65 * ev.watts <= power <= 1.35 * ev.watts:
                votes[label] += 1
    if valid < MIN_CLUSTER_EVENTS:
        return ""
    rates = {label: votes[label] / valid for label in LABELS}
    winners = [label for label, r in rates.items() if r >= 0.60]
    runners = [label for label, r in rates.items() if r >= 0.40]
    if len(winners) == 1 and len(runners) == 1:
        return winners[0]
    return "Unknown"


def train_fleet(
    fit_rows: list[tuple[tuple[float, ...], str]],
    validation: dict[int, list[tuple[tuple[float, ...], str]]],
):
    """Train one pooled cluster classifier and calibrate thresholds on validation homes."""
    from sklearn.ensemble import RandomForestClassifier

    x = [feat for feat, _ in fit_rows]
    y = [label for _, label in fit_rows]
    if not x or "Unknown" not in set(y):
        raise ValueError("Fit clusters must include labeled appliances and Unknown clusters")
    model = RandomForestClassifier(
        n_estimators=300,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=11,
        n_jobs=2,
    )
    model.fit(x, y)
    counts = {str(k): y.count(k) for k in model.classes_}
    val_rows = [(feat, label, home) for home, rows in validation.items() for feat, label in rows]
    if not val_rows:
        return model, {}, counts, {}

    vx = [feat for feat, _, _ in val_rows]
    vy = np.array([label for _, label, _ in val_rows])
    homes = np.array([home for _, _, home in val_rows])
    probs = model.predict_proba(vx)
    thresholds: dict[str, float] = {}
    evidence = {}
    for i, label in enumerate(model.classes_):
        if label not in LABELS:
            continue
        best = probs.argmax(axis=1) == i
        evidence[str(label)] = []
        for thr in (0.45, 0.55, 0.65, 0.75, 0.85, 0.90):
            keep = best & (probs[:, i] >= thr)
            correct = keep & (vy == label)
            support, hits = int(keep.sum()), int(correct.sum())
            correct_homes = np.unique(homes[correct]).tolist()
            evidence[str(label)].append(
                {
                    "threshold": thr,
                    "accepted": support,
                    "correct": hits,
                    "correct_homes": correct_homes,
                }
            )
            if (
                support >= 3
                and len(correct_homes) >= 2
                and hits / support >= MIN_VAL_CLUSTER_PRECISION
            ):
                thresholds[str(label)] = thr
                break
    return model, thresholds, counts, evidence


def label_clusters(
    model, thresholds: dict[str, float], clusters: list[Cluster]
) -> list[tuple[str | None, Cluster, float]]:
    """Assign fleet labels above threshold; uncertain clusters stay None."""
    if not clusters:
        return []
    probs = model.predict_proba([c.features for c in clusters])
    out: list[tuple[str | None, Cluster, float]] = []
    for cluster, row in zip(clusters, probs, strict=True):
        i = int(row.argmax())
        label = str(model.classes_[i])
        conf = float(row[i])
        if label in LABELS and conf >= thresholds.get(label, math.inf):
            out.append((label, cluster, conf))
        else:
            out.append((None, cluster, conf))
    return out


def allocate(
    watts: np.ndarray,
    base: np.ndarray,
    accepted: list[tuple[str, Event, float]],
) -> dict[str, np.ndarray]:
    """Allocate Always On, attributed events, and residual Other with exact meter balance."""
    from app.modules.nilm.services.windows import balance

    finite = np.isfinite(watts)
    ao = np.where(
        finite, np.clip(np.where(np.isfinite(base), base, 0.0), 0.0, watts.clip(min=0)), np.nan
    )
    dynamic = (watts - ao).clip(min=0)

    apps = np.zeros((len(LABELS), len(watts)), dtype=np.float64)
    used = np.zeros(len(watts), dtype=bool)
    for label, ev, conf in sorted(accepted, key=lambda item: (-item[2], -item[1].watts)):
        if conf > 0 and not used[ev.start : ev.end].any():
            used[ev.start : ev.end] = True
            apps[LABELS.index(label), ev.start : ev.end] = ev.watts
    apps[:, ~finite] = np.nan
    balanced, other = balance(dynamic, apps)
    return {
        **dict(zip(LABELS, balanced, strict=True)),
        "Always On": ao,
        "Other": other,
    }


def read_house(
    root: Path, house: int, days: int, *, source: bool, physical: bool = False
) -> pd.DataFrame:
    mapping = {
        label: (channels,) if isinstance(channels, str) else channels
        for label, channels in CHANNELS[house].items()
    }
    cols = ["Unix", "Aggregate", *(c for channels in mapping.values() for c in channels), "Issues"]
    path = root / f"CLEAN_House{house}.csv"
    parts = []
    cutoff = None
    for chunk in pd.read_csv(path, usecols=cols, chunksize=150_000):
        if cutoff is None:
            cutoff = int(chunk["Unix"].iloc[0]) + days * 86400
        keep = chunk["Unix"] < cutoff
        parts.append(chunk.loc[keep])
        if chunk["Unix"].iloc[-1] >= cutoff:
            break
    frame = pd.concat(parts).set_index("Unix").sort_index()
    frame.index = pd.to_datetime(frame.index, unit="s", utc=True)
    issues = frame.pop("Issues").resample("15s", origin="epoch").max()
    frame = frame.where(np.isfinite(frame))
    agg = frame.pop("Aggregate").resample("15s", origin="epoch").mean()
    appliances = frame.clip(upper=10_000)
    appliances = appliances.mask(appliances.notna() & (appliances < 5), 0)
    appliances = appliances.resample("15s", origin="epoch").mean()
    out = pd.DataFrame({"Aggregate": agg, "Issues": issues})
    for label, channels in mapping.items():
        if physical:
            for channel in channels:
                out[f"{label}:{channel}"] = appliances[channel]
        else:
            out[label] = appliances[list(channels)].sum(axis=1, min_count=len(channels))
    if source:
        out.loc[issues.ne(0), out.columns != "Issues"] = np.nan
    return out


def house_clusters_with_truth(
    frame: pd.DataFrame, span_days: float
) -> list[tuple[tuple[float, ...], str]]:
    watts = frame["Aggregate"].to_numpy()
    ts_s = (frame.index.as_unit("ns").asi8 // 10**9).astype(np.int64)
    base = always_on(watts)
    dynamic = np.where(
        np.isfinite(watts),
        np.clip(watts - np.where(np.isfinite(base), base, 0.0), 0.0, None),
        np.nan,
    )
    clusters = cluster_events(extract_events(dynamic, ts_s), span_days)
    samples = {
        label: (frame[label].to_numpy() if label in frame.columns else None) for label in LABELS
    }
    rows: list[tuple[tuple[float, ...], str]] = []
    for c in clusters:
        if lbl := cluster_truth(c, samples):
            rows.append((c.features, lbl))
    return rows


def incumbent(frame: pd.DataFrame, path: Path) -> dict[str, np.ndarray]:
    import torch

    from app.modules.nilm.services import engine, windows

    torch.set_num_threads(2)
    bundle = engine.load(path)
    series = windows.fill_short_gaps(frame["Aggregate"])
    starts = windows.window_starts(
        series.index, series.notna().to_numpy(), bundle.window, bundle.window // 2, False
    )
    predictions = [
        bundle.predict(windows.model_inputs(series, starts[i : i + 128], bundle.window, "UTC"))
        for i in range(0, len(starts), 128)
    ]
    if not predictions:
        raise ValueError("No contiguous windows for the fallback")
    merged = windows.merge(len(frame), starts, bundle.window, np.concatenate(predictions))
    apps, other = windows.balance(series.to_numpy(), merged)
    mapped = {
        FALLBACK_LABEL_MAP.get(lbl, lbl): arr for lbl, arr in zip(bundle.labels, apps, strict=True)
    }
    return {**mapped, "Other": other}


def measure(pred: np.ndarray, true: np.ndarray, label: str) -> dict:
    pred_on = pred >= MIN_ON[label]
    true_on = true >= MIN_ON[label]
    return {
        "bins": int(len(true)),
        "positive_bins": int(true_on.sum()),
        "estimated_on_bins": int(pred_on.sum()),
        "precision": float(np.mean(true_on[pred_on])) if pred_on.any() else None,
        "recall": float(np.mean(pred_on[true_on])) if true_on.any() else None,
        "energy_f1": float(2 * np.minimum(pred, true).sum() / max(pred.sum() + true.sum(), 1e-9)),
        "true_kwh": float(true.sum() * STEP_SECONDS / 3.6e6),
        "estimated_kwh": float(pred.sum() * STEP_SECONDS / 3.6e6),
    }


def evaluate_home(
    frame: pd.DataFrame, model, thresholds: dict[str, float], fallback_path: Path, observe_days: int
) -> dict:
    split = int(frame.index.searchsorted(frame.index[0] + pd.Timedelta(days=observe_days)))
    obs = frame.iloc[:split]
    score = frame.iloc[split:]

    # Step 1-4 on observation prefix (aggregate-only, zero labels)
    obs_w = obs["Aggregate"].to_numpy()
    obs_ts = (obs.index.as_unit("ns").asi8 // 10**9).astype(np.int64)
    obs_ao = always_on(obs_w)
    obs_dyn = np.where(
        np.isfinite(obs_w),
        np.clip(obs_w - np.where(np.isfinite(obs_ao), obs_ao, 0.0), 0.0, None),
        np.nan,
    )
    discovered = cluster_events(extract_events(obs_dyn, obs_ts), float(observe_days))
    labeled = label_clusters(model, thresholds, discovered)
    named_clusters = [(lbl, c, conf) for lbl, c, conf in labeled if lbl is not None]

    # Step 5 on held-out scoring window
    sc_w = score["Aggregate"].to_numpy()
    sc_ts = (score.index.as_unit("ns").asi8 // 10**9).astype(np.int64)
    sc_ao = always_on(sc_w)
    sc_dyn = np.where(
        np.isfinite(sc_w),
        np.clip(sc_w - np.where(np.isfinite(sc_ao), sc_ao, 0.0), 0.0, None),
        np.nan,
    )
    sc_events = extract_events(sc_dyn, sc_ts)

    accepted = match_events(sc_events, labeled)

    sense_out = allocate(sc_w, sc_ao, accepted)
    fb_out = incumbent(score, fallback_path)

    eligible = (score["Issues"].to_numpy() == 0) & np.isfinite(sc_w)
    common = eligible & np.isfinite(fb_out["Other"])

    out: dict = {
        "observe_start": str(frame.index[0]),
        "score_start": str(score.index[0]),
        "score_end": str(score.index[-1]),
        "eligible_bins": int(eligible.sum()),
        "matched_bins": int(common.sum()),
        "discovered_clusters": len(discovered),
        "labeled_clusters": [
            {
                "label": lbl,
                "power_w": round(c.power_med, 1),
                "dur_s": round(c.dur_med * STEP_SECONDS, 1),
                "count": c.count,
                "conf": round(conf, 3),
            }
            for lbl, c, conf in named_clusters
        ],
        "unlabeled_clusters": len(discovered) - len(named_clusters),
        "always_on_kwh": float(
            np.nan_to_num(sense_out["Always On"][common]).sum() * STEP_SECONDS / 3.6e6
        ),
        "other_kwh": float(np.nan_to_num(sense_out["Other"][common]).sum() * STEP_SECONDS / 3.6e6),
        "sense_v2": {},
        "fallback": {},
    }
    for label in LABELS:
        if label in score.columns:
            target = score[label].to_numpy()
            mask = common & np.isfinite(target)
            out["sense_v2"][label] = measure(sense_out[label][mask], target[mask], label)
            out["fallback"][label] = measure(fb_out[label][mask], target[mask], label)
        else:
            # No submeter for this class, so the estimates cannot be scored.
            out["sense_v2"][label] = {
                "metered": False,
                "estimated_kwh": float(sense_out[label][common].sum() * STEP_SECONDS / 3.6e6),
                "estimated_on_bins": int((sense_out[label][common] >= MIN_ON[label]).sum()),
            }
            out["fallback"][label] = {
                "metered": False,
                "estimated_kwh": float(fb_out[label][common].sum() * STEP_SECONDS / 3.6e6),
                "estimated_on_bins": int((fb_out[label][common] >= MIN_ON[label]).sum()),
            }
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=Path("dataset/CLEAN_REFIT_081116"))
    p.add_argument(
        "--fallback", type=Path, default=Path("dataset/models/nilm/house2/nilm_pipeline.pt")
    )
    p.add_argument("--days", type=int, default=42)
    p.add_argument("--observe-days", type=int, default=14)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if not 0 < args.observe_days < args.days:
        p.error("use 0 < observe-days < days")

    fit_rows: list[tuple[tuple[float, ...], str]] = []
    for h in FIT:
        fit_rows.extend(
            house_clusters_with_truth(
                read_house(args.data, h, args.days, source=True), float(args.days)
            )
        )
    validation = {
        h: house_clusters_with_truth(
            read_house(args.data, h, args.observe_days, source=True), float(args.observe_days)
        )
        for h in VALIDATE
    }

    model, thresholds, counts, evidence = train_fleet(fit_rows, validation)
    with args.fallback.open("rb") as file:
        fallback_sha256 = hashlib.file_digest(file, "sha256").hexdigest()
    print("Fleet clusters:", counts, "thresholds:", thresholds, flush=True)
    result = {
        "fit_houses": FIT,
        "validation_houses": VALIDATE,
        "test_houses": TEST,
        "fit_cluster_counts": counts,
        "val_cluster_counts_by_home": {h: len(rows) for h, rows in validation.items()},
        "validation_threshold_evidence": evidence,
        "thresholds": thresholds,
        "fallback_sha256": fallback_sha256,
        "days": args.days,
        "observe_days": args.observe_days,
        "results": {},
    }
    for h in TEST:
        stats = evaluate_home(
            read_house(args.data, h, args.days, source=False),
            model,
            thresholds,
            args.fallback,
            args.observe_days,
        )
        result["results"][h] = stats
        print(
            f"H{h}: discovered={stats['discovered_clusters']}"
            f" labeled={len(stats['labeled_clusters'])}",
            flush=True,
        )
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
