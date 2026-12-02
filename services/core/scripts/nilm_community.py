"""Replay spontaneous REFIT nominations with a fixed library of verified donor examples."""

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from scripts import nilm_generalization as g
from scripts import nilm_sense as s


def recognize(event, library):
    distances = []
    for label, example in library:
        distance = max(
            abs(math.log(event.watts / example.watts)) / 0.09,
            abs(math.log(event.duration / example.duration)) / 0.40,
        )
        if distance <= 1:
            distances.append((distance, label))
    if not distances:
        return None
    nearest = min(distances)[0]
    labels = {label for distance, label in distances if distance == nearest}
    return labels.pop() if len(labels) == 1 else None


def evaluate(groups, votes, library, shift=0):
    counts = Counter()
    classes = defaultdict(Counter)
    for events in groups:
        proposal = recognize(events[3], library)
        if proposal is None:
            continue
        label = s.LABELS[(s.LABELS.index(proposal) + shift) % len(s.LABELS)]
        later = [votes[e] for e in events[4:]]
        verified = Counter(v for v in later if v != "Unknown")
        outcome = "unverified"
        if any(n > len(later) / 2 for n in verified.values()):
            outcome = "supported" if verified[label] > len(later) / 2 else "contradicted"
        counts[outcome] += 1
        classes[label][outcome] += 1
    return {"issued": sum(counts.values()), **counts, "labels": dict(classes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    libraries = {}
    recipients = {}
    plug_groups = {}
    for home in (*s.FIT, *s.TEST):
        frame = s.read_house(args.root, home, 14, source=True)
        events = sorted(
            g.paired_events(frame.Aggregate.to_numpy(), g.timestamps(frame)), key=lambda e: e.end
        )
        votes = g.truth_votes(events, frame)
        if home in s.FIT:
            examples = {}
            for event in events:
                if votes[event] != "Unknown":
                    examples.setdefault(votes[event], event)
            libraries[home] = list(examples.items())
        else:
            buckets = defaultdict(list)
            for event in events:
                buckets[g.signature(event)].append(event)
            oracle_groups = []
            for label in s.LABELS:
                if label not in frame:
                    continue
                separate = defaultdict(list)
                for event in sorted(
                    g.paired_events(frame[label].to_numpy(), g.timestamps(frame)),
                    key=lambda e: e.end,
                ):
                    separate[g.signature(event)].append(event)
                for group in separate.values():
                    if len(group) >= 5:
                        oracle_groups.append((group, dict.fromkeys(group, label)))
            plug_groups[home] = oracle_groups
            recipients[home] = ([group for group in buckets.values() if len(group) >= 4], votes)
    pooled = [example for items in libraries.values() for example in items]
    output = {"donor_labels": {h: [k for k, _ in lib] for h, lib in libraries.items()}, "homes": {}}
    for home, (groups, votes) in recipients.items():
        plug_control = Counter()
        for group, plug_truth in plug_groups[home]:
            for key, value in evaluate([group], plug_truth, pooled).items():
                if key != "labels":
                    plug_control[key] += value
        output["homes"][home] = {
            "isolated_plug_groups_with_future_repeat": len(plug_groups[home]),
            "isolated_plug_predictions": dict(plug_control),
            "nominations": len(groups),
            "recurred_after_nomination": sum(len(group) > 4 for group in groups),
            "pooled": evaluate(groups, votes, pooled),
            "rotated": [evaluate(groups, votes, pooled, i) for i in range(1, len(s.LABELS))],
            "one_donor": {h: evaluate(groups, votes, lib) for h, lib in libraries.items()},
        }
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
