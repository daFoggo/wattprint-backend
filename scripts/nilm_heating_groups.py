"""Freeze aggregate-only recurrent heating groups and replay cross-home naming."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist

from scripts.nilm_generalization import PLEGMA_MONTHS, read_plegma
from scripts.nilm_heating_context import LABELS, OTHER, make_data, score
from scripts.nilm_sense import FIT, TEST, read_house

DAY = 5760


def descriptors(data):
    result = []
    indices = []
    for i, (t, magnitude) in enumerate(zip(data.index, data.amplitude, strict=True)):
        if t < 8 or t + 129 > len(data.power):
            continue
        local = data.power[t - 8 : t + 129]
        if not np.isfinite(local).all():
            continue
        baseline = np.median(local[:8])
        post = (local[8:] - baseline) / magnitude
        falls = np.flatnonzero((post[:-1] < 0.40) & (post[1:] < 0.40))
        duration = 1 + (falls[0] if len(falls) else 128)
        # Compare the post-heating context relative to the initial edge.
        tail = post[min(duration + 4, 112) :]
        result.append(
            [
                np.log(magnitude) / np.log(1.4),
                np.log(duration) / np.log(2),
                np.clip(np.median(tail), -1, 2) / 0.35,
                np.clip(np.median(np.abs(np.diff(tail))), 0, 1) / 0.15,
            ]
        )
        indices.append(i)
    return np.asarray(result).reshape(-1, 4), np.asarray(indices, dtype=int)


def nominate(features, times):
    """Use fixed power/duration cells and bounded dispersion to avoid single-link chaining."""
    groups = defaultdict(list)
    for i, feature in enumerate(features):
        groups[tuple(np.floor(feature[:2] * 2))].append(i)
    verified = []
    for row in groups.values():
        center = np.median(features[row], axis=0)
        members = [i for i in row if np.max(np.abs(features[i] - center)) <= 1]
        if len(members) >= 3 and len(set(times[members] // DAY)) >= 2:
            verified.append((center, members))
    return verified


def label_groups(grouped, ids, evaluated):
    names = {}
    for j, (_, members) in enumerate(grouped):
        votes = Counter(evaluated.y[ids[members]])
        winner, count = votes.most_common(1)[0]
        if winner != OTHER and 3 <= count and count / len(members) >= 0.80:
            names[j] = winner
    return names


def profiles(frame):
    early = make_data(frame.iloc[: 14 * DAY])
    late = make_data(frame.iloc[14 * DAY :])
    features, indices = descriptors(early)
    groups = nominate(features, early.index[indices])
    seeds = np.asarray([row[0] for row in groups]).reshape(-1, 4)
    y = label_groups(groups, indices, early)
    return seeds, y, late


def issue(seeds, library, radius):
    votes = defaultdict(set)
    if len(seeds) and library:
        types, templates = zip(*library, strict=True)
        distances = cdist(seeds, templates, metric="chebyshev")
        for row, col in zip(*np.where(distances <= radius), strict=True):
            votes[int(row)].add(types[col])
    return {i: next(iter(labels)) for i, labels in votes.items() if len(labels) == 1}


def replay(seeds, data):
    features, indices = descriptors(data)
    matches = defaultdict(list)
    if len(seeds) and len(features):
        distance = cdist(features, seeds, metric="chebyshev")
        groups = distance.argmin(axis=1)
        for event, key, error in zip(indices, groups, distance.min(axis=1), strict=True):
            if error <= 1:
                matches[int(key)].append(int(event))
    return matches


def run(seeds, data, library, radius, prefix_audit):
    named = issue(seeds, library, radius)
    groups = replay(seeds, data)
    predictions = np.full(len(data.y), OTHER, dtype=object)
    unknown = {}
    for key, members in groups.items():
        if key in named:
            predictions[members] = named[key]
        else:
            votes = Counter(data.y[members])
            label, hits = votes.most_common(1)[0]
            if label != OTHER and hits >= 2 and hits * 2 > len(members):
                unknown[key] = {
                    "reference_class": label,
                    "events": len(members),
                    "verified": hits,
                    "prefix_confirmed": prefix_audit.get(key) == label,
                }
    return {
        "nominated": len(seeds),
        "recurred": len(groups),
        "named_groups": len(named),
        "verified_suffix_unknown_groups": unknown,
        "scored_events": score(data, (predictions, np.ones(len(predictions))), 0.5),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("refit", "plegma", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    source = {h: profiles(read_house(args.refit, h, 42, source=False)) for h in FIT}
    external_source = {
        h: profiles(read_plegma(args.plegma, h)) for h in PLEGMA_MONTHS if h % 2 == 0
    }
    library = [(name, seeds[i]) for seeds, names, _ in source.values() for i, name in names.items()]
    donor_seen = [
        (name, seeds[i])
        for seeds, names, _ in external_source.values()
        for i, name in names.items()
    ]
    outputs = {
        "refit_library": dict(Counter(name for name, _ in library)),
        "plegma_contributions": dict(Counter(name for name, _ in donor_seen)),
    }
    families = {
        "refit": {h: profiles(read_house(args.refit, h, 42, source=False)) for h in TEST},
        "plegma": {h: profiles(read_plegma(args.plegma, h)) for h in PLEGMA_MONTHS if h % 2 != 0},
    }
    for domain, using in families.items():
        outputs[domain] = {}
        for h, (seeds, prefix_audit, late) in using.items():
            options = library + donor_seen if domain == "plegma" else library
            outputs[domain][h] = {
                "refit_only": run(seeds, late, library, 1, prefix_audit),
                "combined": run(seeds, late, options, 1, prefix_audit),
                "conservative": run(seeds, late, options, 0.5, prefix_audit),
                "class_withheld": {
                    label: run(
                        seeds,
                        late,
                        [(name, vec) for name, vec in options if name != label],
                        1,
                        prefix_audit,
                    )
                    for label in LABELS
                },
            }
    args.out.write_text(json.dumps(outputs, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
