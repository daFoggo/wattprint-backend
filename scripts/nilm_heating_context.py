"""Pool native heating signatures across homes and test unknown rejection."""

import argparse
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy.signal import find_peaks
from sklearn.ensemble import ExtraTreesClassifier

from scripts.nilm_generalization import PLEGMA_MONTHS, read_plegma
from scripts.nilm_sense import FIT, TEST, VALIDATE, read_house

LABELS = ("Kettle", "Washing Machine", "Dishwasher")
OTHER = "Other"


def rising(power):
    series = pd.Series(power)
    before = series.rolling(3).median().shift()
    after = series[::-1].rolling(3).median()[::-1]
    change = (after - before).to_numpy()
    # Require the entire 90-second comparison to be present.
    keep = series.rolling(6).count().shift(-2).to_numpy() == 6
    indices, _ = find_peaks(np.where(keep & np.isfinite(change), change, 0), height=250, distance=4)
    return indices, change[indices]


def context(power, at, edges, *, rich, relative=False):
    indices = at[:, None] + np.arange(-128, 129)
    matrix = np.full(indices.shape, np.nan)
    valid = (indices >= 0) & (indices < len(power))
    matrix[valid] = power[indices[valid]]
    if relative:
        history = matrix[:, 124:128]
        complete = np.isfinite(history).all(axis=1)
        baseline = np.zeros(len(at))
        baseline[complete] = np.median(history[complete], axis=1)
        matrix = (matrix - baseline[:, None]) / edges[:, None]
        matrix[~complete] = np.nan
    cols = [edges]
    with np.errstate(invalid="ignore"):
        for left, right in (
            (-4, 0),
            (0, 4),
            (4, 12),
            (12, 32),
            (-32, -4),
            (32, 64),
            (64, 129),
            (-128, -32),
        ):
            if not rich and (left, right) not in ((-4, 0), (0, 4)):
                break
            section = matrix[:, left + 128 : right + 128]
            clean = np.isfinite(section).all(axis=1)
            rows = np.zeros((len(at), 4))
            rows[clean, 0] = section[clean].mean(axis=1)
            rows[clean, 1] = section[clean].std(axis=1)
            rows[clean, 2] = np.ptp(section[clean], axis=1)
            rows[clean, 3] = 1
            cols.extend(rows.T)
    return np.column_stack(cols).astype(np.float32)


def align(indices, sizes, refs):
    """Find unambiguous one-to-one heating transitions, leaving close conflicts unresolved."""
    hits = {}
    ambiguous = set()
    for label, (events, steps) in refs.items():
        for j, (t, step) in enumerate(zip(events, steps, strict=True)):
            left, right = np.searchsorted(indices, [t - 2, t + 3])
            for i in range(left, right):
                ambiguous.add(i)
                if abs(sizes[i] - step) <= max(70, 0.25 * step):
                    hits.setdefault(i, []).append((label, j))
    counts = Counter(key for possible in hits.values() for key in possible)
    matched = {
        i: possible[0]
        for i, possible in hits.items()
        if len(possible) == 1 and counts[possible[0]] == 1
    }
    return matched, ambiguous


def make_data(frame):
    keep = frame["Issues"].eq(0).to_numpy()
    main = np.where(keep, frame.Aggregate.to_numpy(), np.nan)
    idx, sizes = rising(main)
    refs, coverage, available = {}, {}, []
    for label in LABELS:
        if label in frame:
            watts = np.where(np.isfinite(main), frame[label].to_numpy(), np.nan)
            refs[label] = rising(watts)
            coverage[label] = float(np.isfinite(watts).mean()) if len(watts) else 0.0
            complete = pd.Series(np.isfinite(watts)).rolling(11, center=True).sum().eq(11)
            available.append(complete.to_numpy())
    match, conflicts = align(idx, sizes, refs)
    y = np.full(len(idx), OTHER, dtype=object)
    for i, (label, _) in match.items():
        y[i] = label
    observed = (
        np.logical_and.reduce(available)[idx]
        if len(available) == len(LABELS)
        else np.zeros(len(idx), dtype=bool)
    )
    if conflicts:
        observed[list(conflicts)] = False
    if match:
        observed[list(match)] = True
    return SimpleNamespace(
        x=(
            context(main, idx, sizes, rich=False),
            context(main, idx, sizes, rich=True),
            context(main, idx, sizes, rich=True, relative=True),
        ),
        index=idx,
        power=main,
        amplitude=sizes,
        y=y,
        accepted=observed,
        refs=refs,
        coverage=coverage,
        match=match,
        days=len(frame) / 5760,
    )


def fit(datasets, arm, hidden=None, *, contributions=()):
    keep = [d.accepted & (d.y != hidden) for d in datasets]
    x = np.concatenate([d.x[arm][m] for d, m in zip(datasets, keep, strict=True)])
    y = np.concatenate([d.y[m] for d, m in zip(datasets, keep, strict=True)]).astype(str)
    weight = np.ones(len(y))
    if contributions:
        extra_x, extra_y = zip(*contributions, strict=True)
        x = np.concatenate([x, np.stack(extra_x)])
        y = np.concatenate([y, np.array(extra_y)])
        weight = np.r_[weight, np.full(len(extra_y), 8)]
    return ExtraTreesClassifier(
        n_estimators=96, min_samples_leaf=3, class_weight="balanced", random_state=11, n_jobs=4
    ).fit(x, y, sample_weight=weight)


def infer(d, model, arm):
    if not len(d.y):
        return np.empty(0, dtype=str), np.empty(0)
    probs = model.predict_proba(d.x[arm])
    return model.classes_[probs.argmax(axis=1)], probs.max(axis=1)


def score(d, inferred, cutoff):
    names, confidence = inferred
    names = np.where(confidence >= cutoff, names, OTHER)
    result = {}
    for label in LABELS:
        ref, _ = d.refs.get(label, ([], []))
        correct = int(
            sum(names[i] == label and truth == label for i, (truth, _) in d.match.items())
        )
        wrong = int(sum(names[i] == label and truth != label for i, (truth, _) in d.match.items()))
        issued = int((names == label).sum())
        result[label] = {
            "reference_events": len(ref),
            "matchable_events": sum(truth == label for truth, _ in d.match.values()),
            "issued": issued,
            "correct": correct,
            "verified_wrong": wrong,
            "unverified": issued - correct - wrong,
            "conservative_precision": correct / issued if issued else None,
            "recall": correct / len(ref) if len(ref) else None,
            "coverage": d.coverage.get(label),
        }
    return result


def choose(validation):
    accepted = []
    for cutoff, homes in validation.items():
        issued = sum(row["issued"] for labels in homes.values() for row in labels.values())
        correct = sum(row["correct"] for labels in homes.values() for row in labels.values())
        if issued and correct / issued >= 0.8 and correct >= 10:
            accepted.append((correct, -cutoff))
    return -max(accepted)[1] if accepted else None


def community_transfer(ready, training):
    split = 14 * 5760
    contributors = {h: make_data(frame.iloc[:split]) for h, frame in ready.items() if h % 2 == 0}
    recipients = {h: make_data(frame.iloc[split:]) for h, frame in ready.items() if h % 2 != 0}
    results = {}
    for count in (0, 1, 3):
        examples = []
        provenance = {}
        for home, data in contributors.items():
            supplied = {}
            for label in LABELS:
                ids = np.flatnonzero(data.accepted & (data.y == label))[:count]
                examples.extend((data.x[2][i], label) for i in ids)
                supplied[label] = len(ids)
            provenance[home] = supplied
        model = fit(training, 2, contributions=examples)
        results[str(count)] = {
            "contributors": provenance,
            "recipients": {
                home: score(data, infer(data, model, 2), 0.55) for home, data in recipients.items()
            },
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("refit", "plegma", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    homes = {
        h: make_data(read_house(args.refit, h, 42, source=False)) for h in (*FIT, *VALIDATE, *TEST)
    }
    frames = {h: read_plegma(args.plegma, h) for h in PLEGMA_MONTHS}
    external = {h: make_data(frame) for h, frame in frames.items()}
    training = [homes[h] for h in FIT]
    output = {}
    for i, arm in enumerate(("edge", "context", "relative_context")):
        model = fit([homes[h] for h in FIT], i)
        val = {h: infer(homes[h], model, i) for h in VALIDATE}
        validation = {
            c: {h: score(homes[h], prediction, c) for h, prediction in val.items()}
            for c in (0.4, 0.55, 0.7, 0.8, 0.9, 0.95)
        }
        selected = choose(validation)
        output[arm] = {
            "validation": validation,
            "threshold": selected,
            "refit": {},
            "plegma": {},
        }
        for label, group in (("refit", {h: homes[h] for h in TEST}), ("plegma", external)):
            for home, d in group.items():
                prediction = infer(d, model, i)
                output[arm][label][home] = {
                    "frozen": score(d, prediction, selected if selected is not None else np.inf),
                    "shadow_0.55": score(d, prediction, 0.55),
                }
    for hidden in LABELS:
        model = fit([homes[h] for h in FIT], 1, hidden=hidden)
        output.setdefault("withheld", {})[hidden] = {
            h: {
                "observable_matched": int(sum(label == hidden for label, _ in d.match.values())),
                "named_as_other_known_class": int(
                    sum(
                        label == hidden and predict[i] != OTHER and probability[i] >= 0.55
                        for i, (label, _) in d.match.items()
                    )
                ),
            }
            for h, d in external.items()
            for predict, probability in [infer(d, model, 1)]
        }
    output["community"] = community_transfer(frames, training)
    args.out.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
