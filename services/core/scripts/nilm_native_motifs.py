"""Score unknown recurring motifs against native ECO plug recordings."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from app.modules.nilm.services.windows import runs
from scripts.nilm_eco_residual import ON, channels
from scripts.nilm_fired import summarize
from scripts.nilm_generalization import PLEGMA_MONTHS, read_plegma
from scripts.nilm_injection import event_matches
from scripts.nilm_motif_replay import events, select
from scripts.nilm_sense import MIN_ON

DAY_SECONDS = 86400
PLEGMA_LABEL_MAP = {"Fridge": "cooling", "Kettle": "kettle", "Microwave": "microwave"}
ON_LEVELS = ON | MIN_ON


def join_days(days):
    return np.concatenate([np.r_[day, np.full(15, np.nan)] for day in days])


def intervals(plug, mains, label):
    active = np.isfinite(plug) & (plug >= ON_LEVELS[label])
    valid = np.isfinite(mains) & np.isfinite(plug)
    max_duration = 900 if label in ("kettle", "microwave", "coffee") else 3600
    return [
        (a, b)
        for a, b in runs(active)
        if 10 <= b - a <= max_duration
        and a > 0
        and b < len(plug)
        and valid[a:b].mean() >= 0.90
        and valid[a - 1]
        and valid[b]
    ]


def matched_count(predictions, refs, step):
    return {meter: event_matches(predictions, spans, step) for meter, spans in refs.items()}


def assess(prefix, suffix, refs, step, min_watts):
    templates, seeds = select(prefix, [[], []], step, False, True, min_watts=min_watts)
    before = events(summarize(prefix, step), templates, False, True)
    after = events(summarize(suffix, step), templates, False, True)
    refs_before = {meter: x[0] for meter, x in refs.items()}
    refs_after = {meter: x[1] for meter, x in refs.items()}
    matches = []
    for key, seed in seeds.items():
        seed_matches = matched_count([seed], refs_before, step)
        initial_matches = matched_count(before[key], refs_before, step)
        later_matches = matched_count(after[key], refs_after, step)
        for meter in refs:
            if not seed_matches[meter]:
                continue
            hits, future_hits = initial_matches[meter], later_matches[meter]
            matches.append(
                {
                    "id": key,
                    "meter": meter,
                    "prefix_matches": hits,
                    "prefix_predicted": len(before[key]),
                    "suffix_matches": future_hits,
                    "suffix_predicted": len(after[key]),
                    "verified": (
                        hits >= 2
                        and hits * 2 > len(before[key])
                        and future_hits >= 2
                        and future_hits * 2 > len(after[key])
                    ),
                }
            )
    prefix_owners = {}
    for row in matches:
        if row["prefix_matches"] >= 2 and 2 * row["prefix_matches"] > row["prefix_predicted"]:
            prefix_owners.setdefault(row["id"], set()).add(row["meter"])
    for row in matches:
        row["verified"] &= prefix_owners.get(row["id"]) == {row["meter"]}
    return {
        "nominations": len(seeds),
        "ambiguous_prefix_ids": sorted(
            key for key, owners in prefix_owners.items() if len(owners) > 1
        ),
        "suffix_predictions": sum(map(len, after.values())),
        "verified_meters": sorted({row["meter"] for row in matches if row["verified"]}),
        "candidate_matches": matches,
    }, {key: feature(trace) for key, trace in templates}


def feature(trace):
    body = trace[2:-2]
    amplitude = float(np.median(body))
    normalized = np.interp(
        np.linspace(0, len(body) - 1, 16), np.arange(len(body)), body / amplitude
    )
    return np.log(amplitude), np.log(len(body)), normalized


def transfer(features, library, *, compare_shape):
    names = {}
    for key, (power, duration, shape) in features.items():
        possible = set()
        for label, (a, d, example) in library:
            if abs(power - a) > np.log(1.5) or abs(duration - d) > np.log(2):
                continue
            if compare_shape and np.sqrt(np.mean((shape - example) ** 2)) > 0.30:
                continue
            possible.add(label)
        if len(possible) == 1:
            names[key] = possible.pop()
    return names


def enroll(result, features, labels):
    by_id = {}
    for row in result["candidate_matches"]:
        if row["prefix_matches"] >= 2 and 2 * row["prefix_matches"] > row["prefix_predicted"]:
            by_id.setdefault(row["id"], []).append(row)
    for rows in by_id.values():
        if len(rows) == 1:
            row = rows[0]
            yield (
                row["meter"],
                labels[row["meter"]],
                features[row["id"]],
                (row["prefix_matches"] / row["prefix_predicted"], row["prefix_matches"]),
            )


def representatives(options, limit=3):
    picked = []
    for label, vector, _ in sorted(options, key=lambda row: row[2], reverse=True):
        power, duration, shape = vector
        duplicate = any(
            abs(power - amp) <= np.log(1.15)
            and abs(duration - width) <= np.log(1.25)
            and np.sqrt(np.mean((shape - template) ** 2)) <= 0.15
            for _, (amp, width, template) in picked
        )
        if not duplicate:
            picked.append((label, vector))
            if len(picked) == limit:
                break
    return picked


def label_metrics(matched, names, labels):
    verified = [row for row in matched if row["verified"]]
    covered = {row["meter"] for row in verified if names.get(row["id"]) == labels[row["meter"]]}
    unnamed = {row["meter"] for row in verified if row["id"] not in names}
    wrong = {
        row["meter"]
        for row in verified
        if row["id"] in names and names[row["id"]] != labels[row["meter"]]
    }
    distinguishable = {row["id"]: labels[row["meter"]] for row in verified}
    supported = sum(distinguishable.get(key) == name for key, name in names.items())
    contradicted = sum(
        key in distinguishable and distinguishable[key] != name for key, name in names.items()
    )
    return {
        "named_ids": len(names),
        "supported_named_ids": supported,
        "contradicted_named_ids": contradicted,
        "unverified_named_ids": len(names) - supported - contradicted,
        "known_correct_meters": sorted(covered),
        "known_wrong_meters": sorted(wrong),
        "has_verified_unnamed_id": sorted(unnamed),
    }


def eco_inputs(root, spec):
    days, meter = spec["days"], spec["mains"]
    keys = ("p", "p_l1", "p_l2", "p_l3")
    native = [channels(root, day, meter, keys, step=1) for day in days]
    plug = {}
    for meter, label in spec["plugs"].items():
        values = [
            channels(root, day, meter, ("p",), step=1)[0]
            if (root / f"{day}-{meter}.bin").is_file()
            else np.full(DAY_SECONDS, np.nan)
            for day in days
        ]
        plug[meter] = (label, join_days(values[:2]), join_days(values[2:]))
    mains = {
        key: (join_days([day[i] for day in native[:2]]), join_days([day[i] for day in native[2:]]))
        for i, key in enumerate(keys)
    }
    return mains, plug


def plegma_inputs(root, home):
    bins = DAY_SECONDS // 15
    frame = read_plegma(root, int(home)).iloc[: 5 * bins]
    values = frame.where(frame["Issues"].eq(0)).drop(columns="Issues")

    # Expand the already binned series solely to reuse the native replay coordinate convention.
    # The matcher rebins it to the same 15-second grid, including missing samples.
    def pair(series):
        days = np.repeat(series.to_numpy().reshape(5, bins), 15, axis=1)
        return join_days(days[:2]), join_days(days[2:])

    mains = {"p": pair(values.pop("Aggregate"))}
    plug = {
        f"H{home}/{label}": (PLEGMA_LABEL_MAP.get(label, label), *pair(values[label]))
        for label in values
    }
    return mains, plug


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "manifest", "out"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--step", type=int, choices=(1, 15), default=1)
    parser.add_argument("--min-watts", type=int, choices=(40, 200), default=200)
    parser.add_argument("--dataset", choices=("eco", "plegma"), default="eco")
    args = parser.parse_args()
    homes = json.loads(args.manifest.read_text())
    frozen_windows = {str(home): list(months) for home, months in PLEGMA_MONTHS.items()}
    if args.dataset == "plegma" and (args.step != 15 or homes != frozen_windows):
        parser.error("Plegma requires all frozen houses and the native 15-second grid")
    output = {}
    by_home = {}
    for home, spec in homes.items():
        if args.dataset == "eco":
            mains, plug = eco_inputs(args.root, spec)
        else:
            mains, plug = plegma_inputs(args.root, home)
        output[home] = {}
        features_by_view = {}
        donors = defaultdict(list)
        labels = {plug_meter: values[0] for plug_meter, values in plug.items()}
        for key, (prefix, suffix) in mains.items():
            spans = {
                plug_meter: (intervals(a, prefix, label), intervals(b, suffix, label))
                for plug_meter, (label, a, b) in plug.items()
            }
            result, features = assess(prefix, suffix, spans, args.step, args.min_watts)
            features_by_view[key] = features
            for plug_meter, label, vector, rank in enroll(result, features, labels):
                donors[plug_meter].append((label, vector, rank))
            result["reference"] = {
                plug_meter: {
                    "class": plug[plug_meter][0],
                    "prefix_episodes": len(a),
                    "suffix_episodes": len(b),
                    "prefix_coverage": float(
                        (np.isfinite(prefix) & np.isfinite(plug[plug_meter][1])).mean()
                    ),
                    "suffix_coverage": float(
                        (np.isfinite(suffix) & np.isfinite(plug[plug_meter][2])).mean()
                    ),
                }
                for plug_meter, (a, b) in spans.items()
            }
            output[home][key] = result
        by_home[home] = (features_by_view, labels, donors)
        print(
            home, {view: row["verified_meters"] for view, row in output[home].items()}, flush=True
        )
    for home, (feature_rows, labels, _) in by_home.items():
        sources = {
            meter: (donor, representatives(options))
            for donor, (_, _, pool) in by_home.items()
            if donor != home
            for meter, options in pool.items()
        }
        library = [items[0] for _, items in sources.values()]
        extended = [item for _, items in sources.values() for item in items]
        donor_homes = sorted({donor for donor, _ in sources.values()})
        for view, result in output[home].items():
            features = feature_rows[view]
            named = transfer(features, library, compare_shape=True)
            levels = transfer(features, library, compare_shape=False)
            result["community"] = {
                "source_plugs": {
                    meter: {"home": donor, "class": items[0][0], "motifs": len(items)}
                    for meter, (donor, items) in sources.items()
                },
                "shape": label_metrics(result["candidate_matches"], named, labels),
                "level_duration": label_metrics(result["candidate_matches"], levels, labels),
                "multiple_shape": label_metrics(
                    result["candidate_matches"],
                    transfer(features, extended, compare_shape=True),
                    labels,
                ),
                "multiple_level_duration": label_metrics(
                    result["candidate_matches"],
                    transfer(features, extended, compare_shape=False),
                    labels,
                ),
                "multiple_leave_donor_out": {
                    donor: label_metrics(
                        result["candidate_matches"],
                        transfer(
                            features,
                            [item for h, items in sources.values() if h != donor for item in items],
                            compare_shape=True,
                        ),
                        labels,
                    )
                    for donor in donor_homes
                },
                "held_class": {
                    label: label_metrics(
                        [r for r in result["candidate_matches"] if labels[r["meter"]] == label],
                        transfer(
                            features,
                            [(k, x) for k, x in extended if k != label],
                            compare_shape=True,
                        ),
                        labels,
                    )
                    for label in sorted(set(labels.values()))
                },
            }
    args.out.write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    main()
