"""Discover recurring aggregate motifs on a prefix and replay their IDs on the suffix."""

import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from app.modules.nilm.services.windows import runs
from scripts.nilm_fired import summarize
from scripts.nilm_injection import (
    CUT,
    event_matches,
    observed_events,
    reference_events,
    replays,
    signature,
    vector,
)
from scripts.nilm_trace_probe import candidates


def motifs(raw, step, min_watts):
    values = summarize(raw, step)
    for event, _ in observed_events(raw, step, min_watts=min_watts):
        a, b = event.start, event.end
        if a < 2 or b + 2 > len(values):
            continue
        window = values[a - 2 : b + 2]
        if not np.isfinite(window).all():
            continue
        baseline = max(np.median(window[:2]), np.median(window[-2:]))
        shape = np.maximum(window[2:-2] - baseline, 0)
        if np.median(shape) >= min_watts / 2:
            yield a, b, np.r_[0, 0, shape, 0, 0]


def variants(templates, elastic):
    for key, trace in templates:
        yield key, trace
        if elastic:
            body = trace[2:-2]
            for scale in (0.75, 1, 1.25):
                adjusted = np.interp(
                    np.linspace(0, len(body) - 1, max(2, round(len(body) * scale))),
                    np.arange(len(body)),
                    body,
                )
                for gain in (0.8, 1, 1.2):
                    if scale != 1 or gain != 1:
                        yield key, np.r_[0, 0, adjusted * gain, 0, 0]


def events(watts, templates, rectangle, elastic):
    occupied = np.zeros(len(watts), dtype=bool)
    found = {key: [] for key, _ in templates}
    for _, start, key, values in sorted(
        candidates(watts, variants(templates, elastic), rectangle),
        key=lambda row: (row[0], row[1], row[2]),
    ):
        end = start + len(values)
        if not occupied[start:end].any():
            occupied[start:end] = True
            found[key].append(SimpleNamespace(start=start, end=end))
    return found


def select(raw, source, step, rectangle, elastic, *, min_watts=200):
    power = summarize(raw, step)
    known = [profile for trace in source[0] if (profile := signature(trace, step)) is not None]
    picked = []
    seeds = {}
    seen = np.zeros(len(power), dtype=bool)
    for start, end, shape in motifs(raw, step, min_watts):
        if seen[start:end].mean() >= 0.5:
            continue
        profile = vector(float(np.median(shape[2:-2])), (end - start) * step)
        if any(np.max(np.abs(profile - item)) <= 1 for item in known):
            continue
        key = len(picked)
        result = events(power, [(key, shape)], rectangle, elastic)
        recurring = result[key]
        peers = [e for e in recurring if e.end <= start or e.start >= end]
        if peers:
            picked.append((key, shape))
            seeds[key] = SimpleNamespace(start=start, end=end)
            seen[start:end] = True
            for peer in peers:
                seen[peer.start : peer.end] = True
    return picked, seeds


def assess(raw, truth, control, source, step, rectangle, elastic=False, *, same_seeds=False):
    templates, seeds = select(raw[:CUT], source, step, rectangle and not same_seeds, elastic)
    suffix = summarize(raw[CUT:], step)
    clean = summarize(control[CUT:], step)
    future = events(suffix, templates, rectangle, elastic)
    negative = events(clean, templates, rectangle, elastic)
    target = truth[1]
    refs = reference_events(target[CUT:], np.isfinite(raw[CUT:]))
    prefix_refs = reference_events(target[:CUT], np.isfinite(raw[:CUT]))
    prefix = events(summarize(raw[:CUT], step), templates, rectangle, elastic)
    rows = [
        {
            "id": key,
            "seed_matches_reference": bool(event_matches([seeds[key]], prefix_refs, step)),
            "prefix_events": len(prefix[key]),
            "prefix_correct": event_matches(prefix[key], prefix_refs, step),
            "events": len(repeats),
            "correct": event_matches(repeats, refs, step),
            "negative_events": len(negative[key]),
        }
        for key, repeats in future.items()
    ]
    oracle = []
    for a, b in runs(target[:CUT] >= 200):
        # Use the same sampling-grid alignment as the matched-filter seed.
        aligned = summarize(target[a - a % step : b + (-b) % step], step)
        shape = np.r_[0, 0, aligned, 0, 0]
        key = len(oracle)
        found = events(suffix, [(key, shape)], rectangle, elastic)
        oracle.append({"events": len(found[key]), "correct": event_matches(found[key], refs, step)})
    return {
        "nominated": len(templates),
        "reference_episodes": len(refs),
        "stable_ids": sum(
            r["seed_matches_reference"]
            and r["prefix_correct"] >= 2
            and r["prefix_correct"] * 2 > r["prefix_events"]
            and r["correct"] >= 2
            and r["correct"] * 2 > r["events"]
            for r in rows
        ),
        "candidate_results": rows,
        "local_plug_oracle": oracle,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "manifest", "out"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--channel", choices=("p", "p_l1"), default="p")
    args = parser.parse_args()
    houses = json.loads(args.manifest.read_text())
    result = {}
    for key, _, _, _, raw, truth, source, background, _ in replays(
        args.root, houses, channel=args.channel
    ):
        result[key] = {}
        for step in (1, 15):
            result[key][str(step)] = {
                arm: assess(
                    raw,
                    truth,
                    background,
                    source,
                    step,
                    "rectangle" in arm,
                    arm.startswith("elastic"),
                    same_seeds=arm.endswith("shared"),
                )
                for arm in (
                    "shape",
                    "rectangle",
                    "elastic_shape",
                    "elastic_rectangle",
                    "elastic_rectangle_shared",
                )
            }
    args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
