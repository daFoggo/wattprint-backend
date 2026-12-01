"""Recurring multi-state discovery and verification on native Plegma programs."""

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from app.modules.nilm.services.windows import runs
from scripts.nilm_generalization import PLEGMA_MONTHS, paired_events, read_plegma, timestamps
from scripts.nilm_injection import event_matches
from scripts.nilm_sense import FIT, TEST, read_house

DAY = 5760
CLASSES = ("Washing Machine", "Dishwasher")
SCALE = np.log([1.25, 2, 1.25, 2, 2])


@dataclass(frozen=True)
class Sequence:
    start: int
    end: int
    second: int


def signatures(watts, time):
    edges = paired_events(watts, time)
    starts = np.array([e.start for e in edges])
    output, vectors = [], []
    missing = np.r_[0, np.cumsum(~np.isfinite(watts))]
    for first in edges:
        a, b = starts.searchsorted([first.end + 8, first.end + 121])
        for second in edges[a:b]:
            if max(first.watts, second.watts) < 300 or missing[second.end] != missing[first.start]:
                continue
            output.append(Sequence(first.start, second.end, second.start))
            vectors.append(
                np.log(
                    [
                        first.watts,
                        first.duration,
                        second.watts,
                        second.duration,
                        second.start - first.end,
                    ]
                )
                / SCALE
            )
    return output, np.asarray(vectors).reshape(-1, 5)


def spaced(ids, sequences):
    selected = []
    end = -1
    for i in sorted(ids, key=lambda j: sequences[j].end):
        if sequences[i].start >= end:
            selected.append(i)
            end = sequences[i].end
    return selected


def nominate(sequences, vectors):
    if not sequences:
        return np.empty((0, 5))
    tree = cKDTree(vectors)
    shapes = []
    seen = set()
    for index, v in enumerate(vectors):
        if index in seen:
            continue
        near = tree.query_ball_point(v, 0.5, p=np.inf)
        support = spaced(near, sequences)
        if len({sequences[i].start // DAY for i in support}) >= 3:
            shapes.append(v)
            seen.update(near)
    return np.asarray(shapes).reshape(-1, 5)


def replay(shapes, sequences, vectors):
    if not len(shapes):
        return []
    distance, index = cKDTree(shapes).query(vectors, p=np.inf)
    groups = defaultdict(list)
    for row, (d, key) in enumerate(zip(distance, index, strict=True)):
        if d <= 0.5:
            groups[int(key)].append(row)
    return [[sequences[j] for j in spaced(groups[i], sequences)] for i in range(len(shapes))]


def reference(watts, valid):
    programs = []
    observed = np.isfinite(watts)
    groups = []
    for start, end in runs(observed & (watts >= 8)):
        if groups and start - groups[-1][1] <= 60:
            first, _, active = groups[-1]
            groups[-1] = (first, end, active + end - start)
        else:
            groups.append((start, end, end - start))
    usable = valid & observed
    for start, end, active in groups:
        if start < 60 or end + 60 > len(watts) or active < 8 or not 16 <= end - start <= 1440:
            continue
        if (
            usable[start:end].mean() >= 0.95
            and observed[start - 60 : start].mean() >= 0.90
            and observed[end : end + 60].mean() >= 0.90
        ):
            programs.append((start, end))
    return programs


def load(frame, *, relative=False):
    frame = frame.iloc[: 28 * DAY]
    prefix, suffix = frame.iloc[: 14 * DAY], frame.iloc[14 * DAY :]
    segments, refs, coverage = [], [], []
    for item in (prefix, suffix):
        watts = item["Aggregate"].to_numpy()
        valid = item["Issues"].eq(0).to_numpy() & np.isfinite(watts)
        sequence, vector = signatures(np.where(valid, watts, np.nan), timestamps(item))
        if relative:
            vector[:, 2] -= vector[:, 0]
            vector[:, 0] = 0
        segments.append((sequence, vector))
        refs.append({k: reference(item[k].to_numpy(), valid) for k in CLASSES if k in item})
        coverage.append(
            {k: float((valid & np.isfinite(item[k])).mean()) for k in CLASSES if k in item}
        )
    shapes = nominate(*segments[0])
    past, later = [replay(shapes, *segment) for segment in segments]
    donors = {}
    rows = []
    for i, (before, after) in enumerate(zip(past, later, strict=True)):
        owners = []
        for label, ref in refs[0].items():
            hits = event_matches(before, ref, 1)
            if hits >= 2 and 2 * hits > len(before) and coverage[0][label] >= 0.95:
                owners.append(label)
        if len(owners) == 1:
            donors[i] = owners[0]
        rows.append(
            {
                "id": i,
                "prefix_predictions": len(before),
                "suffix_predictions": len(after),
                "programs_matched": {
                    lab: event_matches(after, ref, 1) for lab, ref in refs[1].items()
                },
                "prefix_owner": donors.get(i),
            }
        )
    opportunity = {label: event_matches(segments[1][0], ref, 1) for label, ref in refs[1].items()}
    return shapes, donors, rows, refs, coverage, opportunity


def names(shapes, library):
    result = {}
    for i, shape in enumerate(shapes):
        votes = {label for label, x in library if np.max(np.abs(shape - x)) <= 1}
        if len(votes) == 1:
            result[i] = votes.pop()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--dataset", choices=("plegma", "refit"), default="plegma")
    parser.add_argument("--relative-power", action="store_true")
    args = parser.parse_args()
    if args.dataset == "plegma":
        target = tuple(PLEGMA_MONTHS)
        sources = target
        homes = {h: load(read_plegma(args.root, h), relative=args.relative_power) for h in target}
    else:
        target, sources = TEST, FIT
        homes = {
            h: load(read_house(args.root, h, 28, source=False), relative=args.relative_power)
            for h in (*sources, *target)
        }
    result = {}
    for home in target:
        shapes, donors, rows, refs, coverage, opportunity = homes[home]
        library = [
            (label, vector[i])
            for other, (vector, verified, *_) in homes.items()
            if other != home and other in sources
            for i, label in verified.items()
        ]
        prediction = names(shapes, library)
        confirmed = []
        wrong_when_withheld = defaultdict(int)
        for row in rows:
            label = row["prefix_owner"]
            if not label or coverage[1][label] < 0.95:
                continue
            hits = row["programs_matched"][label]
            if hits >= 2 and 2 * hits > row["suffix_predictions"]:
                i = row["id"]
                confirmed.append({"id": i, "label": label, "community_name": prediction.get(i)})
                withheld = names(shapes[i : i + 1], [(k, x) for k, x in library if k != label])
                wrong_when_withheld[label] += len(withheld)
        result[home] = {
            "program_counts": [{k: len(v) for k, v in split.items()} for split in refs],
            "coverage": coverage,
            "candidate_count": len(rows),
            "library_classes": sorted({label for label, _ in library}),
            "uncurated_pair_matches": opportunity,
            "locally_verified_prefix": len(donors),
            "named": len(prediction),
            "stable": confirmed,
            "wrong_when_withheld": dict(wrong_when_withheld),
            "best_observed_hits": {
                label: max((r["programs_matched"][label] for r in rows), default=0)
                for label in refs[1]
            },
        }
        print(home, result[home], flush=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
