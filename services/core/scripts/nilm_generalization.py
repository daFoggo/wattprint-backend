"""Offline paired-edge NILM and frozen household evaluation."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from app.modules.nilm.services.windows import balance, runs
from scripts import nilm_sense as v2

BINS_PER_DAY = 5760
OBSERVE = 14 * BINS_PER_DAY
LEGACY_PLEGMA = (3, 4, 11)
HORIZON = 42 * BINS_PER_DAY
PLEGMA_MONTHS = {
    2: ("2022-10", "2022-11"),
    3: ("2022-08", "2022-09"),
    4: ("2022-11", "2022-12"),
    5: ("2023-02", "2023-03"),
    6: ("2023-04", "2023-05"),
    7: ("2022-12", "2023-01"),
    8: ("2023-04", "2023-05"),
    9: ("2023-03", "2023-04"),
    10: ("2023-05", "2023-06"),
    11: ("2023-05", "2023-06"),
    12: ("2023-04", "2023-05"),
    13: ("2022-11", "2022-12"),
}
PLEGMA_LABELS = {
    "fridge": "Fridge",
    "kettle": "Kettle",
    "microwave": "Microwave",
    "washing_machine": "Washing Machine",
    "dishwasher": "Dishwasher",
}


def baseload(watts: np.ndarray, window: int = 11_520) -> np.ndarray:
    lower = pd.Series(watts).rolling(window, min_periods=1).quantile(0.05).to_numpy()
    return np.clip(lower, 0, watts.clip(min=0))


def paired_events(watts: np.ndarray, ts: np.ndarray, *, fast: bool = False) -> list[v2.Event]:
    """Match opposite changes using distinct edges, even when their intervals overlap."""
    candidates = []
    for left, right in runs(np.isfinite(watts)):
        delta = np.diff(watts[left:right])
        edges = np.flatnonzero(np.abs(delta) >= 35)
        rises: list[tuple[int, float]] = []
        pos = 0
        while pos < len(edges):
            i = int(edges[pos])
            magnitude = float(delta[i])
            pos += 1
            if pos < len(edges) and edges[pos] == i + 1 and magnitude * delta[i + 1] > 0:
                magnitude += float(delta[i + 1])
                pos += 1
            index = left + i + 1
            rises = [(start, up) for start, up in rises if index - start <= (900 if fast else 240)]
            if magnitude > 0:
                rises.append((index, magnitude))
                continue
            down = -magnitude
            matches = []
            for j, (start, up) in enumerate(rises):
                duration = index - start
                minimum, maximum = (10, 900) if fast else ((2, 180) if up >= 350 else (8, 240))
                error = abs(up - down) / max(up, down)
                if minimum <= duration <= maximum and abs(up - down) <= max(20, 0.22 * up):
                    matches.append((error + 0.02 * math.log(duration), j))
            if matches:
                _, j = min(matches)
                start, up = rises.pop(j)
                level = (up + down) / 2
                body = watts[start:index]
                flatness = float(np.median(np.abs(body - np.median(body)))) / level
                candidates.append(
                    v2.Event(
                        start,
                        index,
                        int(ts[start]),
                        "high" if up >= 350 else "low",
                        level,
                        index - start,
                        up,
                        down,
                        flatness,
                    )
                )
    return sorted(candidates, key=lambda e: e.start)


def signature(ev: v2.Event) -> tuple[str, int, int]:
    return ev.scale, math.floor(math.log(ev.watts) / 0.09), math.floor(math.log(ev.duration) / 0.40)


def cluster(events: list[v2.Event], bounded: bool = False) -> list[v2.Cluster]:
    if bounded:
        by_signature: dict[tuple[str, int, int], list[v2.Event]] = {}
        for ev in events:
            by_signature.setdefault(signature(ev), []).append(ev)
        return [cluster_of(items) for items in by_signature.values() if len(items) >= 4]

    from sklearn.cluster import DBSCAN

    clusters = []
    for scale in ("high", "low"):
        members = [event for event in events if event.scale == scale]
        if len(members) < 3:
            continue
        points = np.log([[e.watts, e.duration] for e in members]) / [0.09, 0.40]
        groups = DBSCAN(eps=1.0, min_samples=4).fit_predict(points)
        buckets: dict[int, list[v2.Event]] = {}
        for event, group in zip(members, groups, strict=True):
            if group != -1:
                buckets.setdefault(int(group), []).append(event)
        for items in buckets.values():
            if len(items) < 4:
                continue
            clusters.append(cluster_of(items))
    return clusters


def cluster_of(items: list[v2.Event]) -> v2.Cluster:
    scale = items[0].scale
    shape = v2._cluster_features(scale, items, 14)
    return v2.Cluster(scale, shape[1], shape[3], len(items), shape, tuple(items))


def timestamps(frame: pd.DataFrame) -> np.ndarray:
    return frame.index.as_unit("ns").asi8 // 10**9


def truth_votes(events: list[v2.Event], frame: pd.DataFrame) -> dict[v2.Event, str]:
    """Weak labels compare both plug edges and their timing. Used only on source homes."""
    matches: dict[v2.Event, list[tuple[str, v2.Event]]] = {ev: [] for ev in events}
    ts = timestamps(frame)
    for label in v2.LABELS:
        if label not in frame:
            continue
        refs = paired_events(frame[label].to_numpy(), ts)
        starts = np.array([e.start for e in refs])
        for event in events:
            a, b = starts.searchsorted([event.start - 2, event.start + 3])
            matches[event].extend(
                (label, ref)
                for ref in refs[a:b]
                if abs(event.end - ref.end) <= 3
                and abs(event.watts - ref.watts) <= max(25, 0.25 * ref.watts)
            )
    use = Counter(match for candidates in matches.values() for match in candidates)
    return {
        ev: candidates[0][0] if len(candidates) == 1 and use[candidates[0]] == 1 else "Unknown"
        for ev, candidates in matches.items()
    }


def features(group: v2.Cluster) -> tuple[float, ...]:
    # Use electrical shape and recurrence. Clock-of-day fractions shift by country and schedule.
    return group.features[:12]


def event_features(group: v2.Cluster, event: v2.Event) -> tuple[float, ...]:
    return (*features(group), event.watts, event.duration, event.flatness, event.up / event.down)


def fit_rows(frame: pd.DataFrame, mode: str) -> list[tuple[tuple[float, ...], str]]:
    rows = []
    for offset in range(0, len(frame) - OBSERVE + 1, OBSERVE):
        chunk = frame.iloc[offset : offset + OBSERVE]
        events = paired_events(chunk["Aggregate"].to_numpy(), timestamps(chunk))
        votes = truth_votes(events, chunk)
        for group in cluster(events, bounded=mode == "bounded"):
            if mode != "cluster":
                rows.extend((event_features(group, ev), votes[ev]) for ev in group.events)
            else:
                counts = Counter(votes[e] for e in group.events)
                label, count = counts.most_common(1)[0]
                rows.append((features(group), label if count * 2 > group.count else "Unknown"))
    return rows


def train(data: Path, mode: str):
    from sklearn.ensemble import RandomForestClassifier

    fit = []
    sources = {}
    for home in v2.FIT:
        frame = v2.read_house(data, home, 42, source=True)
        rows = fit_rows(frame, mode)
        sources[home] = {
            "complete_14_day_windows": len(frame) // OBSERVE,
            "rows_by_label": dict(Counter(label for _, label in rows)),
        }
        fit.extend(rows)
    x, y = zip(*fit, strict=True)
    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=6,
        min_samples_leaf=3,
        class_weight="balanced",
        random_state=11,
        n_jobs=2,
    ).fit(x, y)
    return model, dict(Counter(y)), sources


def estimates(
    aggregate: pd.Series, model, thresholds: dict[str, float], mode: str
) -> dict[str, np.ndarray]:
    """Prediction receives only aggregate. Full segments are backfilled after their OFF edge."""
    watts = aggregate.to_numpy()
    ts = aggregate.index.as_unit("ns").asi8 // 10**9
    groups = cluster(paired_events(watts[:OBSERVE], ts[:OBSERVE]), bounded=mode == "bounded")
    points = [
        [event_features(group, ev) for ev in group.events]
        if mode != "cluster"
        else [features(group)]
        for group in groups
    ]
    all_points = [point for group_points in points for point in group_points]
    probabilities = model.predict_proba(all_points) if all_points else np.empty((0, 0))
    offset = 0
    labeled = []
    for group, group_points in zip(groups, points, strict=True):
        end = offset + len(group_points)
        row = probabilities[offset:end].mean(axis=0)
        offset = end
        i = int(np.argmax(row))
        label = str(model.classes_[i])
        name = label if row[i] >= thresholds.get(label, math.inf) else None
        labeled.append((group, name))

    by_signature = {signature(group.events[0]): label for group, label in labeled}
    apps = np.zeros((len(v2.LABELS), len(watts)))
    for ev in paired_events(watts[OBSERVE:], ts[OBSERVE:]):
        if mode == "bounded":
            matches = {by_signature.get(signature(ev))}
        else:
            matches = {label for group, label in labeled if v2.match_cluster(ev, group)}
        if len(matches) == 1:
            label = matches.pop()
            if label is not None:
                apps[v2.LABELS.index(label), OBSERVE + ev.start : OBSERVE + ev.end] += ev.watts
    base = baseload(watts)
    apps[:, ~np.isfinite(watts)] = np.nan
    loads, other = balance(watts - base, apps)
    return {**dict(zip(v2.LABELS, loads, strict=True)), "Always On": base, "Other": other}


def scores(
    frame: pd.DataFrame, prediction: dict[str, np.ndarray], *, comparison=None
) -> dict[str, dict]:
    score = frame.iloc[OBSERVE:]
    metered = np.isfinite(score["Aggregate"].to_numpy())
    valid = score["Issues"].eq(0).to_numpy() & metered
    expected = HORIZON - OBSERVE
    out = {}
    for label in v2.LABELS:
        if label not in frame:
            continue
        actual = score[label].to_numpy()
        pred = prediction[label][OBSERVE:]
        truth_mask = valid & np.isfinite(actual)
        mask = truth_mask & np.isfinite(pred)
        if comparison is not None:
            mask &= np.isfinite(comparison[label])
        observed = truth_mask & (actual >= v2.MIN_ON[label])
        row = v2.measure(pred[mask], actual[mask], label)
        row["positive_intervals"] = sum(
            1 for a, b in runs(observed) if b - a >= 2 and a > 0 and truth_mask[a - 1]
        )
        row["aggregate_coverage"] = float(metered.sum() / expected)
        row["reference_coverage"] = float(truth_mask.sum() / expected)
        row["coverage"] = float(mask.sum() / expected)
        if comparison is not None:
            row["fallback"] = v2.measure(comparison[label][mask], actual[mask], label)
        row["absolute_kwh_error"] = abs(row["estimated_kwh"] - row["true_kwh"])
        out[label] = row
    return out


def promotion(rows: list[dict]) -> bool:
    eligible = [
        r
        for r in rows
        if r["aggregate_coverage"] >= 0.95
        and r["reference_coverage"] >= 0.95
        and r["positive_intervals"] >= 10
    ]
    return (
        len(eligible) >= 3
        and all(
            r["coverage"] >= 0.95 and (r["precision"] or 0) >= 0.75 and (r["recall"] or 0) >= 0.30
            for r in eligible
        )
        and np.median([r["energy_f1"] for r in eligible]) >= 0.45
    )


def calibrate(model, refit: Path, mode: str) -> tuple[dict[str, float], dict]:
    thresholds = {}
    evidence = {}
    frames = {h: v2.read_house(refit, h, 42, source=False) for h in v2.VALIDATE}
    for cutoff in (0.45, 0.60, 0.75, 0.85):
        allowed = dict.fromkeys(v2.LABELS, cutoff)
        metrics = {
            h: scores(f, estimates(f["Aggregate"], model, allowed, mode)) for h, f in frames.items()
        }
        evidence[str(cutoff)] = metrics
        for label in v2.LABELS:
            rows = [
                result[label]
                for result in metrics.values()
                if label in result
                and result[label]["positive_intervals"] >= 10
                and result[label]["reference_coverage"] >= 0.95
            ]
            if (
                len(rows) >= 2
                and all((r["precision"] or 0) >= 0.75 and (r["recall"] or 0) >= 0.30 for r in rows)
                and np.median([r["energy_f1"] for r in rows]) >= 0.45
            ):
                thresholds.setdefault(label, cutoff)
    return thresholds, evidence


def read_plegma(root: Path, home: int) -> pd.DataFrame:
    folder = root / f"House_{home:02d}" / "Electric_data"
    months = PLEGMA_MONTHS[home]
    start = pd.Timestamp(f"{months[0]}-01", tz="UTC")
    end = start + pd.Timedelta(days=42)
    cols = ["timestamp", "P_agg", "issues", *PLEGMA_LABELS]
    rows = pd.concat(
        pd.read_csv(folder / month, usecols=lambda key: key in cols)
        for month in (f"{m}.csv" for m in months)
    )
    time = pd.to_datetime(rows.pop("timestamp"), utc=True)
    rows = rows.loc[(time >= start) & (time < end)].set_index(time[(time >= start) & (time < end)])
    rows = rows.where(np.isfinite(rows))
    issues = rows.pop("issues").resample("15s", origin="epoch").max()
    frame = rows.resample("15s", origin="epoch").mean()
    frame = frame.reindex(pd.date_range(start, end, freq="15s", inclusive="left"))
    return frame.rename(columns={"P_agg": "Aggregate", **PLEGMA_LABELS}).assign(Issues=issues)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refit", type=Path, default=Path("dataset/CLEAN_REFIT_081116"))
    parser.add_argument("--plegma", type=Path)
    parser.add_argument(
        "--fallback", type=Path, help="Also score REFIT diagnostic homes against House 2."
    )
    parser.add_argument("--mode", choices=("cluster", "event", "bounded"), default="bounded")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    model, counts, sources = train(args.refit, args.mode)
    thresholds, validation = calibrate(model, args.refit, args.mode)
    result = {
        "mode": args.mode,
        "source_counts": counts,
        "source_homes": sources,
        "thresholds": thresholds,
        "validation": validation,
    }
    print("Fit clusters:", counts, "thresholds:", thresholds, flush=True)

    if args.plegma:
        if args.mode != "bounded":
            parser.error("the external set is reserved for the frozen bounded candidate")
        # Fixed homes and dates. A missing archive or month fails instead of shrinking the holdout.
        external = {}
        shadow = {}
        for home in PLEGMA_MONTHS:
            f = read_plegma(args.plegma, home)
            external[home] = scores(f, estimates(f["Aggregate"], model, thresholds, args.mode))
            trial = dict.fromkeys(v2.LABELS, 0.45)
            shadow[home] = scores(f, estimates(f["Aggregate"], model, trial, args.mode))
        result["external"] = external
        result["external_shadow_at_0_45"] = shadow
        result["external_months"] = PLEGMA_MONTHS
        result["external_excluded_from_promotion"] = LEGACY_PLEGMA
        result["promotion"] = {
            label: bool(
                promotion(
                    [r[label] for h, r in external.items() if label in r and h not in LEGACY_PLEGMA]
                )
            )
            for label in v2.LABELS
        }
        print("Promotion:", result["promotion"], flush=True)
    if args.fallback:
        diagnostics = {}
        for home in v2.TEST:
            f = v2.read_house(args.refit, home, 42, source=False)
            fallback = v2.incumbent(f.iloc[OBSERVE:], args.fallback)
            diagnostics[home] = scores(
                f, estimates(f["Aggregate"], model, thresholds, args.mode), comparison=fallback
            )
            print(f"REFIT H{home} comparator complete", flush=True)
        result["refit_diagnostics"] = diagnostics
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
