"""Equal-budget REFIT replay for choosing which community candidate to verify."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist

from scripts import nilm_generalization as g
from scripts import nilm_sense as s


def candidates(frame):
    events = g.paired_events(frame.Aggregate.to_numpy(), g.timestamps(frame))
    groups = defaultdict(list)
    for event in sorted(events, key=lambda e: e.end):
        groups[g.signature(event)].append(event)
    return events, groups


def plug_steps(events, frame):
    """Independent weak reference: measured plug rise above both flanking baselines."""
    channels = {
        column: frame[column].to_numpy() for column in frame if column.split(":")[0] in s.LABELS
    }
    votes = {}
    for event in events:
        labels = []
        start, end = event.start, event.end
        if start >= 3 and end + 3 <= len(frame):
            for label, values in channels.items():
                window = values[start - 3 : end + 3]
                if not np.isfinite(window).all():
                    continue
                body = np.median(window[3:-3])
                changes = body - np.array([np.median(window[:3]), np.median(window[-3:])])
                if np.max(np.abs(changes - event.watts)) <= max(20, 0.3 * event.watts):
                    labels.append(label)
        votes[event] = labels[0] if len(labels) == 1 else "Unknown"
    return votes


def records(root, home, role, voter, *, physical=False):
    frame = s.read_house(root, home, 14 if role == "test" else 7, source=True, physical=physical)
    week = 7 * g.BINS_PER_DAY
    prefix = frame.iloc[:week]
    events, groups = candidates(prefix)
    votes = voter(events, prefix) if role == "donor" else {}
    future, future_votes = {}, {}
    if role == "test":
        suffix = frame.iloc[week:]
        events, future = candidates(suffix)
        future_votes = voter(events, suffix)
    rows = []
    for key, members in groups.items():
        if len(members) < 4:
            continue
        x = np.log(
            [np.median([e.watts for e in members]), np.median([e.duration for e in members])]
        )
        labels = Counter(future_votes[e] for e in future.get(key, []))
        truth = next((lab for lab, n in labels.items() if n * 2 > labels.total()), "Unknown")
        visibility = (
            "no_repeat"
            if not labels
            else "no_resolved_vote"
            if labels.total() == labels["Unknown"]
            else "supported"
            if truth != "Unknown"
            else "insufficient_consensus"
        )
        donor_class = votes.get(members[3], "Unknown").split(":")[0]
        rows.append((home, x / [0.09, 0.40], donor_class, truth.split(":")[0], visibility, truth))
    return rows


def select(arm, donors, similarities, demand_weights, seed, budget):
    rng = np.random.default_rng(seed)
    donor_x = np.array([r[1] for r in donors])
    neighborhood = np.exp(-0.5 * cdist(donor_x, donor_x, "chebyshev") ** 2)
    covered = np.zeros(len(demand_weights))
    counts = np.ones((len(donors), len(s.LABELS) + 1))
    selected = []
    for _ in range(min(budget, len(donors))):
        p = counts / counts.sum(axis=1, keepdims=True)
        entropy = -np.sum(p * np.log(p), axis=1)
        if arm == "demand":
            gain = np.maximum(similarities - covered, 0) @ demand_weights
            score = gain * entropy
        elif arm == "uncertainty":
            score = entropy.copy()
        else:
            score = np.ones(len(donors))
        score[selected] = -np.inf
        best = np.flatnonzero(np.isclose(score, score.max(), atol=1e-12, rtol=0))
        j = int(rng.choice(best))
        selected.append(j)
        label = donors[j][2]
        col = (*s.LABELS, "Unknown").index(label)
        counts[:, col] += neighborhood[j]
        # Even an unresolved query spends budget and consumes the opportunity to inspect that ID.
        covered = np.maximum(covered, similarities[j])
    return selected


def score(donors, recipients, selected, distances):
    verified = [j for j in selected if donors[j][2] != "Unknown"]
    counts = Counter()
    identities = set()
    devices = set()
    for i, (home, _, _, truth, _, physical_id) in enumerate(recipients):
        if not verified:
            continue
        d = distances[verified, i]
        if d.min() > 1:
            continue
        labels = {
            donors[j][2] for j, near in zip(verified, np.isclose(d, d.min()), strict=True) if near
        }
        if len(labels) != 1:
            continue
        predicted = labels.pop()
        if truth == "Unknown":
            counts["unverified"] += 1
        elif truth == predicted:
            counts["supported"] += 1
            identities.add((home, truth))
            if ":" in physical_id:
                devices.add((home, physical_id))
        else:
            counts["contradicted"] += 1
    return dict(
        counts,
        resolved_queries=len(verified),
        supported_home_classes=len(identities),
        supported_devices=len(devices),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--reference",
        choices=("edges", "plug-step", "shifted-plug-step", "physical", "shifted-physical"),
        default="edges",
    )
    args = p.parse_args()

    def voter(events, frame):
        if args.reference == "edges":
            return g.truth_votes(events, frame)
        if args.reference.startswith("shifted-"):
            frame = frame.shift(239)
        return plug_steps(events, frame)

    sets = [
        [
            row
            for h in homes
            for row in records(
                args.root, h, role, voter, physical=args.reference.endswith("physical")
            )
        ]
        for role, homes in (("donor", s.FIT), ("demand", s.VALIDATE), ("test", s.TEST))
    ]
    donors, demand, recipients = sets
    x, u, y = [np.array([row[1] for row in items]) for items in sets]
    sim = np.maximum(1 - cdist(x, u, "chebyshev"), 0)
    sizes = Counter(row[0] for row in demand)
    weights = np.array([1 / sizes[row[0]] for row in demand])
    distances = cdist(x, y, "chebyshev")
    output = {
        "candidates": list(map(len, sets)),
        "reference": args.reference,
        "visibility": dict(Counter(r[4] for r in recipients)),
        "matchable_reference_ids": sum(
            any(d[2] == row[3] and distances[j, i] <= 1 for j, d in enumerate(donors))
            for i, row in enumerate(recipients)
            if row[3] != "Unknown"
        ),
        "test_reference": dict(Counter(r[3] for r in recipients)),
        "physical_reference": {
            str(h): dict(Counter(r[5] for r in recipients if r[0] == h and ":" in r[5]))
            for h in s.TEST
        },
        "all_queries": score(donors, recipients, range(len(donors)), distances),
        "runs": {},
    }
    for arm in ("random", "uncertainty", "demand"):
        output["runs"][arm] = [
            score(donors, recipients, select(arm, donors, sim, weights, seed, 10), distances)
            for seed in range(20)
        ]
    args.output.write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    main()
