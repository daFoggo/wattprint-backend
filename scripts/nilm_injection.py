"""Controlled continuous ECO replay of unknown-load discovery and one-shot enrollment."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import median_filter

from app.modules.nilm.services.windows import balance, runs
from scripts.nilm_fired import read_day, summarize
from scripts.nilm_generalization import paired_events

LABELS = ("kettle", "coffee")
CUT = 22005
SPLITS = ((("h1-p4", "h2-p7"), ("h5-p2", "h6-p4")), (("h2-p7", "h1-p4"), ("h6-p4", "h5-p2")))


def episodes(root, days, meter):
    items = []
    for day in days:
        _, ch = read_day(root / f"{day}-{meter}.bin")
        p = ch["p"]
        for start, end in runs(p >= 200):
            if start and end < len(p) and 10 <= end - start <= 900:
                trace = np.asarray(p[start:end], dtype=float)
                flanks = p[[start - 1, end]]
                if np.isfinite(trace).all() and np.isfinite(flanks).all() and (flanks >= 0).all():
                    items.append(trace)
    return items


def inject(background, traces):
    truth = np.zeros((len(LABELS), len(background)))
    for label_idx, events in enumerate(traces):
        for i, event in enumerate(events):
            # Alternate class starts and vary 15-second alignment between repetitions.
            start = 3600 + 6900 * i + 1807 * label_idx + 7 * i
            end = start + len(event)
            if end > len(background):
                raise ValueError("Injected event would cross replay boundary")
            truth[label_idx, start:end] = event
    return background + truth.sum(axis=0), truth


def vector(amplitude, duration):
    return np.log([amplitude, duration]) / np.log([1.5, 2.0])


def signature(trace, step):
    if step == 1:
        return vector(float(np.median(trace)), len(trace))
    aligned = summarize(np.pad(trace, (0, (-len(trace)) % step)), step)
    active = aligned >= 200
    return (
        vector(float(np.median(aligned[active])), int(active.sum()) * step)
        if active.any()
        else None
    )


def observed_events(raw, step, *, min_watts=200):
    power = summarize(raw, step)
    filtered = power.copy()
    if step == 1:
        for a, b in runs(np.isfinite(power)):
            filtered[a:b] = median_filter(power[a:b], size=3, mode="nearest")
    events = paired_events(filtered, np.arange(len(power)) * step, fast=step == 1)
    return [
        (event, vector(event.watts, event.duration * step))
        for event in events
        if event.watts >= min_watts
    ]


def observe(raw, step, *, min_repeats=3):
    groups = {}
    # Nominate on recurrence before naming. Adjacent signatures can share one anchor.
    for event, profile in observed_events(raw, step):
        anchor = next(
            (key for key in groups if np.max(np.abs(profile - key)) <= 0.5), tuple(profile)
        )
        groups.setdefault(anchor, []).append((event, profile))
    return {key: value for key, value in groups.items() if len(value) >= min_repeats}


def classify(groups, library):
    out = {}
    for key, records in groups.items():
        target = np.median([x for _, x in records], axis=0)
        labels = {label for label, profile in library if np.max(np.abs(target - profile)) <= 1}
        if len(labels) == 1:
            out[key] = labels.pop()
    return out


def audit(raw, background, truth, source, step, history):
    groups = observe(raw, step)
    clean_groups = observe(background, step)
    nuisance = [
        np.median([x for _, x in rows], axis=0)
        for day in history
        for rows in observe(day, step).values()
    ]
    factor = 15 // step
    power = summarize(raw, step)
    bg = summarize(background, 15)
    eligible = np.isfinite(bg)
    reference = np.stack([summarize(t, 15) for t in truth])
    result = {"nominated": len(groups), "background_nominees": len(clean_groups)}
    for count in (0, 1, 3):
        library = [
            (label, features)
            for label, trace_list in zip(LABELS, source, strict=True)
            for trace in trace_list[: (3 if label == "kettle" else count)]
            if (features := signature(trace, step)) is not None
        ]
        result[str(count)] = {}
        for policy, rival in (("fleet", []), ("history_abstain", nuisance)):
            named = classify(groups, [*library, *(("background", x) for x in rival)])
            prediction = np.zeros((len(LABELS), len(power)))
            unknown = np.zeros(len(power), bool)
            for key, records in groups.items():
                for event, _ in records:
                    window = slice(event.start, event.end)
                    if named.get(key) in LABELS:
                        row = LABELS.index(named[key])
                        prediction[row, window] = np.maximum(prediction[row, window], event.watts)
                    elif named.get(key) != "background":
                        unknown[window] = True
            native_estimates, native_other = balance(power, prediction)
            estimation = np.stack([summarize(row, factor) for row in native_estimates])
            other = summarize(native_other, factor)
            unknown = summarize(unknown, factor) >= 0.5
            outside = eligible & (reference.sum(axis=0) == 0)
            metrics = {}
            for i, label in enumerate(LABELS):
                active = eligible & (reference[i] >= 200)
                est = estimation[i, eligible]
                y = reference[i, eligible]
                denom = (est + y).sum()
                metrics[label] = {
                    "energy_f1": float(2 * np.minimum(est, y).sum() / denom) if denom else None,
                    "unknown_coverage": float(unknown[active].mean()) if active.any() else None,
                    "unknown_precision": (
                        float((unknown & active).sum() / (unknown & eligible).sum())
                        if (unknown & eligible).any()
                        else None
                    ),
                    "wrong_label_watt_seconds": float(estimation[1 - i, active].sum() * 15),
                    "observable_activation_bins": int(active.sum()),
                }
            # Before coffee enrollment, the correct residual includes coffee and natural background.
            residual_ref = bg + (reference[1] if count == 0 else 0)
            control = classify(clean_groups, [*library, *(("background", x) for x in rival)])
            result[str(count)][policy] = {
                "verified_examples": {
                    label: sum(lab == label for lab, _ in library) for label in LABELS
                },
                "named_groups": sum(label in LABELS for label in named.values()),
                "false_watt_seconds_outside_injections": float(estimation[:, outside].sum() * 15),
                "clean_named_groups": sum(label in LABELS for label in control.values()),
                "other_mae_w": float(np.abs(other[eligible] - residual_ref[eligible]).mean()),
                "other_mae_w_full_target": float(np.abs(other[eligible] - bg[eligible]).mean()),
                "loads": metrics,
            }
    return result


def event_matches(candidates, references, step):
    pairs = []
    for ci, event in enumerate(candidates):
        start, end = event.start * step, event.end * step
        for ri, (left, right) in enumerate(references):
            intersection = max(0, min(right, end) - max(left, start))
            union = max(right, end) - min(left, start)
            if intersection * 2 >= union:
                pairs.append((intersection / union, ci, ri))
    used_candidates, used_references = set(), set()
    for _, ci, ri in sorted(pairs, reverse=True):
        if ci not in used_candidates and ri not in used_references:
            used_candidates.add(ci)
            used_references.add(ri)
    return len(used_references)


def reference_events(target, valid):
    return [(a, b) for a, b in runs(target >= 200) if valid[a:b].mean() >= 0.90]


def stability(raw, truth, step, source, *, min_repeats=3):
    cut = CUT
    groups = observe(raw[:cut], step, min_repeats=min_repeats)
    later = {key: [] for key in groups}
    for event, features in observed_events(raw[cut:], step):
        if not groups:
            break
        distance, key = min((np.max(np.abs(features - anchor)), anchor) for anchor in groups)
        if distance <= 0.5:
            later[key].append(event)
    kettle_only = [
        ("kettle", features)
        for trace in source[0]
        if (features := signature(trace, step)) is not None
    ]
    unnamed = set(groups) - classify(groups, kettle_only).keys()
    ref = reference_events(truth[1, cut:], np.isfinite(raw[cut:]))
    outcomes = []
    for key in sorted(unnamed):
        hits = event_matches(later[key], ref, step)
        outcomes.append({"events": len(later[key]), "coffee_matches": hits})
    return {
        "prefix_nominees": len(groups),
        "unnamed_prefix_nominees": len(unnamed),
        "observable_coffee_suffix_events": len(ref),
        "unknown_ids": outcomes,
        "ids_with_two_matches_and_majority_precision": sum(
            row["coffee_matches"] >= 2 and row["coffee_matches"] * 2 > row["events"]
            for row in outcomes
        ),
    }


def replays(root, houses, *, channel="p"):
    for i, split in enumerate(SPLITS):
        source, traces = [], []
        for donor, receiver in split:
            source.append(episodes(root, houses[donor[1]]["days"], donor)[:3])
            traces.append(episodes(root, houses[receiver[1]]["days"][2:], receiver)[:6])
        for home in ("3", "4"):
            item = houses[home]
            day = item["days"][2 + i]
            _, data = read_day(root / f"{day}-{item['mains']}.bin")
            background = np.where(data[channel] >= 0, data[channel], np.nan)
            history = []
            for prior in item["days"][:2]:
                _, values = read_day(root / f"{prior}-{item['mains']}.bin")
                history.append(np.where(values[channel] >= 0, values[channel], np.nan))
            total, truth = inject(background, traces)
            yield f"{i}-H{home}", split, day, traces, total, truth, source, background, history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "manifest", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    houses = json.loads(args.manifest.read_text())
    result = {}
    for case, split, day, traces, total, truth, source, background, history in replays(
        args.root, houses
    ):
        result[case] = {
            "source_receiver": split,
            "background_day": day,
            "injected_cycles": [len(t) for t in traces],
            "stable_unknown_ids": {
                str(step): stability(total, truth, step, source) for step in (1, 15)
            },
            "stable_unknown_ids_two_repeats": {
                str(step): stability(total, truth, step, source, min_repeats=2) for step in (1, 15)
            },
            "scores": {
                str(step): audit(total, background, truth, source, step, history)
                for step in (1, 15)
            },
        }
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
