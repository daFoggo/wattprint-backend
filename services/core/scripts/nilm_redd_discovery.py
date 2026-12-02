"""REDD replay with aggregate-only nomination and leave-home-out verified profiles."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from app.modules.nilm.services.windows import runs
from scripts.nilm_generalization import paired_events, signature
from scripts.nilm_phase_tracks import trackers
from scripts.nilm_redd_slice import load_day

DAY = 5760
PREFIX = 2 * DAY
THRESHOLDS = {"refrigerator": 40, "dishwaser": 300, "microwave": 400}


def nominate(mains):
    groups = defaultdict(list)
    for day, legs in enumerate(mains):
        for view, watts in enumerate((*legs, legs.sum(axis=0))):
            for event in paired_events(watts, np.arange(DAY) * 15):
                groups[(view, *signature(event))].append((day, event))
    profiles, tracks = {}, {}
    for key, events in groups.items():
        observed = [ev for day, ev in events if day < 2]
        if len(observed) < 4:
            continue
        profiles[key] = np.log(
            [np.median([ev.watts for ev in observed]), np.median([ev.duration for ev in observed])]
        ) / [0.09, 0.40]
        track = np.zeros(len(mains) * DAY, dtype=bool)
        for day, ev in events:
            track[day * DAY + ev.start : day * DAY + ev.end] = True
        tracks[key] = track
    return profiles, tracks


def amplitude_bank(mains, views):
    profiles, tracks = {}, {}
    for view in views:
        daily = [
            trackers(
                legs[view] if view < len(legs) else legs.sum(axis=0), max_amplitude=3200, min_bins=2
            )
            for legs in mains
        ]
        for i, amplitude in enumerate(daily[0][0]):
            prefix_lengths = [
                end - start for _, rows in daily[:2] for start, end in runs(rows[i] > 0)
            ]
            if len(prefix_lengths) >= 4:
                key = (view, i)
                profiles[key] = np.log([amplitude, np.median(prefix_lengths)]) / [0.09, 0.40]
                tracks[key] = np.concatenate([rows[i] > 0 for _, rows in daily])
    return profiles, tracks


def metrics(track, ref, mains, label):
    available = np.isfinite(ref) & mains
    on = (ref >= THRESHOLDS[label]) & available
    pred = track & available
    tp = int((on & pred).sum())
    positive = int(on.sum())
    issued = int(pred.sum())
    return {
        "precision": tp / issued if issued else None,
        "recall": tp / positive if positive else None,
        "f1": 2 * tp / (positive + issued) if positive + issued else 0,
        "coverage": float(available.mean()),
        "positive_runs": sum(
            1
            for observed, keep in zip(on.reshape(-1, DAY), available.reshape(-1, DAY), strict=True)
            for left, _ in runs(observed)
            if left and keep[left - 1]
        ),
        "positive_bins": positive,
        "predicted_bins": issued,
    }


def supported(row):
    return (
        row["coverage"] >= 0.90
        and row["positive_runs"] >= 4
        and (row["precision"] or 0) >= 0.75
        and (row["recall"] or 0) >= 0.30
    )


def load_house(root, house, item, arm):
    mains = np.stack([load_day(root, day, f"h{house}-mains") for day in item["days"]])
    valid = np.isfinite(mains).all(axis=1).ravel()
    # Use one availability mask for all views.
    mains = np.where(valid.reshape(-1, 1, DAY), mains, np.nan)
    if arm == "paired":
        profiles, tracks = nominate(mains)
    else:
        views = (2,) if arm == "total" else (0, 1, 2)
        profiles, tracks = amplitude_bank(mains, views)
    refs = {
        label: np.concatenate([load_day(root, day, meter)[0] for day in item["days"]])
        for meter, label in item["meters"].items()
        if label in THRESHOLDS
    }
    early_valid = valid[:PREFIX]
    shifted_valid = np.roll(early_valid.reshape(-1, DAY), 239, axis=1).ravel()
    paired_valid = early_valid & shifted_valid
    donor = {}
    for label, ref in refs.items():
        options = []
        for key, track in tracks.items():
            row = metrics(track[:PREFIX], ref[:PREFIX], valid[:PREFIX], label)
            shifted = np.roll(track[:PREFIX].reshape(-1, DAY), 239, axis=1).ravel()
            aligned = metrics(track[:PREFIX], ref[:PREFIX], paired_valid, label)
            control = metrics(shifted, ref[:PREFIX], paired_valid, label)
            if supported(row) and aligned["f1"] - control["f1"] >= 0.15:
                options.append((row["f1"], key))
        if options:
            donor[label] = max(options)[1]
    return profiles, tracks, refs, valid, donor


def predict(profiles, library, radius=1, margin=None):
    named = {}
    for key, profile in profiles.items():
        distance_by_class = {}
        for label, example in library:
            distance = float(np.max(np.abs(profile - example)))
            distance_by_class[label] = min(distance_by_class.get(label, np.inf), distance)
        ordered = sorted((distance, label) for label, distance in distance_by_class.items())
        if not ordered or ordered[0][0] > radius:
            continue
        runner_up = ordered[1][0] if len(ordered) > 1 else np.inf
        if (margin is None and runner_up > radius) or (
            margin is not None and runner_up - ordered[0][0] > margin
        ):
            named[key] = ordered[0][1]
    return named


def repeat_profile(profile, track, valid):
    durations, periods = [], []
    for start in (0, DAY):
        end = start + DAY
        x = track[start:end]
        keep = valid[start:end]
        previous = None
        for left, right in runs(x):
            durations.append(right - left)
            if previous is not None and keep[previous:left].all():
                periods.append(left - previous)
            previous = left
    if not periods:
        return None
    durations = np.array(durations)
    log_duration = np.log(durations)
    median = np.median(log_duration)
    return np.array(
        [
            profile[0] * 0.09,
            median,
            np.median(np.abs(log_duration - median)),
            np.log(np.median(periods)),
            np.log(track[:PREFIX].sum() / valid[:PREFIX].sum()),
        ]
    ) / [np.log(2), np.log(2), 0.5, np.log(2), np.log(3)]


def repeat_profiles(data):
    profiles, tracks, _, valid, _ = data
    return {
        key: vector
        for key, profile in profiles.items()
        if (vector := repeat_profile(profile, tracks[key], valid)) is not None
    }


def evaluate(data, library, repeat_library):
    profiles, tracks, refs, valid, _ = data
    detections = {}
    all_named = predict(profiles, library)
    tolerant_named = predict(profiles, library, radius=3)
    repeated = repeat_profiles(data)
    repeat_named = predict(repeated, repeat_library, margin=0.20)
    level_duration = {key: vector[:2] for key, vector in repeated.items()}
    level_library = [(label, vector[:2]) for label, vector in repeat_library]
    unmeasured_names = sorted(set(repeat_named.values()) - refs.keys())
    for label, ref in refs.items():
        candidates = {
            key: metrics(track[PREFIX:], ref[PREFIX:], valid[PREFIX:], label)
            for key, track in tracks.items()
        }
        detectable = [key for key, row in candidates.items() if supported(row)]
        detections[label] = {
            "detectable": len(detectable),
            "best_oracle_f1": max((r["f1"] for r in candidates.values()), default=0),
            "coverage": float((np.isfinite(ref[PREFIX:]) & valid[PREFIX:]).mean()),
            "arms": {},
        }
        withheld = [(lab, x) for lab, x in library if lab != label]
        for arm, named in (
            ("all", all_named),
            ("held_class", predict(profiles, withheld)),
            ("tolerant", tolerant_named),
            ("tolerant_held_class", predict(profiles, withheld, radius=3)),
            ("repeat", repeat_named),
            ("repeat_level_duration", predict(level_duration, level_library, margin=0.20)),
            (
                "repeat_held_class",
                predict(
                    repeated, [(lab, x) for lab, x in repeat_library if lab != label], margin=0.20
                ),
            ),
        ):
            assigned = [tracks[key][PREFIX:] for key, lab in named.items() if lab == label]
            estimate = np.any(assigned, axis=0) if assigned else np.zeros(len(ref) - PREFIX, bool)
            detections[label]["arms"][arm] = {
                **metrics(estimate, ref[PREFIX:], valid[PREFIX:], label),
                "named_candidates": len(named),
                "detectable_correct_name": sum(named.get(k) == label for k in detectable),
                "detectable_wrong_name": sum(k in named and named[k] != label for k in detectable),
                "detectable_unnamed": sum(k not in named for k in detectable),
            }
    return detections, unmeasured_names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "manifest", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--arm", choices=("paired", "total", "legs"), default="paired")
    parser.add_argument("--source-manifest", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    data = {
        house: load_house(args.root, house, item, args.arm)
        for house, item in manifest.items()
        if item["days"]
    }
    sources = data
    if args.source_manifest is not None:
        source_manifest = json.loads(args.source_manifest.read_text())
        for home, item in manifest.items():
            if set(item["days"]) & set(source_manifest.get(home, {}).get("days", [])):
                raise ValueError(f"Source and evaluation dates overlap for H{home}")
        sources = {
            home: load_house(args.root, home, item, args.arm)
            for home, item in source_manifest.items()
            if item["days"]
        }
    repeated = {home: repeat_profiles(row) for home, row in sources.items()}
    result = {}
    for house, row in data.items():
        library = [
            (label, other[0][key])
            for source, other in sources.items()
            if source != house
            for label, key in other[4].items()
        ]
        repeat_library = [
            (label, repeated[source][key])
            for source, other in sources.items()
            if source != house
            for label, key in other[4].items()
            if key in repeated[source]
        ]
        circuits, unmeasured = evaluate(row, library, repeat_library)
        result[house] = {
            "nominees": len(row[0]),
            "donations": list(row[4]),
            "library_labels": [label for label, _ in library],
            "library_sources": [
                {"home": source, "label": label, "candidate": key}
                for source, other in sources.items()
                if source != house
                for label, key in other[4].items()
            ],
            "repeat_library_labels": [label for label, _ in repeat_library],
            "circuits": circuits,
            "repeat_names_without_reference": unmeasured,
        }
    args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
