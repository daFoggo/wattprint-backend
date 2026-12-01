"""Unsupervised per-phase step trackers with optional first-day plug confirmation."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import median_filter

from app.modules.nilm.services.windows import runs
from scripts.nilm_discovery_probe import DAY
from scripts.nilm_fired import read_day, summarize
from scripts.nilm_sense import measure
from scripts.nilm_sequence import read_eco


def trackers(power, *, max_amplitude=400, min_bins=8):
    levels = int(np.floor(12 * np.log(max_amplitude / 40) / np.log(4))) + 1
    amplitudes = 40 * 4 ** (np.arange(levels) / 12)
    output = np.zeros((len(amplitudes), len(power)), dtype=np.float32)
    for a, b in runs(np.isfinite(power) & (power >= 0)):
        x = median_filter(power[a:b], size=3, mode="nearest")
        delta = np.diff(x, prepend=x[0])
        indices, steps = [], []
        # Accumulate monotone ramps so a transition split over meter bins keeps its size.
        for sign in (-1, 1):
            for start, end in runs(sign * delta >= 8):
                indices.append(start)
                steps.append(delta[start:end].sum())
        order = np.argsort(indices)
        times = np.asarray(indices, dtype=int)[order]
        changes = np.asarray(steps)[order]
        for row, amp in enumerate(amplitudes):
            mask = np.abs(np.abs(changes) - amp) <= 0.20 * amp
            current = None
            for t, step in zip(times[mask], changes[mask], strict=True):
                if step > 0:
                    current = t
                elif current is not None:
                    if min_bins <= t - current <= 240:
                        output[row, a + current : a + t] = amp
                    current = None
    return amplitudes, output


def query_replay(xs, truth, valid, ranked):
    ids = [r[0] for r in sorted(ranked, key=lambda r: -r[1])]
    tracks = np.vstack([xs[ids], np.zeros(xs.shape[1])])
    states = tracks >= 40
    mask = valid[2 * DAY :]
    results = {}
    for arm in ("none", "scheduled", "disagreement"):
        errors = np.zeros(len(tracks), dtype=int)
        queries = []
        for bin_index in range(DAY):
            if arm == "none" or len(queries) == 4:
                break
            t = DAY + bin_index
            if arm == "scheduled":
                ask = bin_index in (720, 2160, 3600, 5040)
            else:
                fraction = states[errors == errors.min(), t].mean()
                ask = 0.25 <= fraction <= 0.75 and (not queries or t - queries[-1] >= 240)
            if ask:
                queries.append(t)
                if valid[t]:
                    errors += states[:, t] != (truth[t] >= 40)
        chosen = int(np.argmin(errors))
        results[arm] = {
            "queries": len(queries),
            "answered": sum(bool(valid[t]) for t in queries),
            **measure(tracks[chosen, 2 * DAY :][mask], truth[2 * DAY :][mask], "Fridge"),
        }
    best = max(ranked, key=lambda r: r[2]) if ranked else None
    estimate = xs[best[0], 2 * DAY :] if best else np.zeros(len(mask))
    results["day_one_plug"] = measure(estimate[mask], truth[2 * DAY :][mask], "Fridge")
    return results


def audit_devices(xs, refs, valid, ranked, keys):
    """Assess physical channels individually and nominate verified donor profiles."""
    results, profiles = {}, {}
    for meter, truth in refs.items():
        available = valid & np.isfinite(truth)
        prefix = available[:DAY]
        suffix = available[DAY:]
        fits = [
            (measure(xs[i, :DAY][prefix], truth[:DAY][prefix], "Fridge"), i, profile)
            for i, _, _, profile, _ in ranked
        ]
        eligible = [
            (fit, i, profile)
            for fit, i, profile in fits
            if prefix.mean() >= 0.95
            and fit["positive_bins"] > 0
            and fit["positive_bins"] / fit["bins"] <= 0.95
            and (fit["precision"] or 0) >= 0.75
            and (fit["recall"] or 0) >= 0.30
            and fit["energy_f1"] >= 0.45
        ]
        selected = max(eligible or fits, key=lambda r: r[0]["energy_f1"], default=None)
        if eligible and selected is not None:
            profiles[meter] = selected[2]
        pred = xs[selected[1], DAY:] if selected else np.zeros(len(suffix))
        results[meter] = {
            "tracker": keys[selected[1]] if selected else None,
            "verified_day_one": meter in profiles,
            "day_one_fit": selected[0] if selected else None,
            "test": measure(pred[suffix], truth[DAY:][suffix], "Fridge"),
            "test_coverage": float(suffix.mean()),
        }
    return results, profiles


def evaluate(root, item, *, split_phase=True):
    frame = read_eco(root, item)
    truth = frame.Fridge.to_numpy()
    total = frame.Aggregate.to_numpy()
    days = []
    keys = []
    for index, day in enumerate(item["days"]):
        if not split_phase:
            amps, xs = trackers(total[index * DAY : (index + 1) * DAY])
            days.append(xs)
            keys = [("total", round(float(amp), 1)) for amp in amps]
            continue
        _, m = read_day(root / f"{day}-{item['meters'][0]}.bin")
        candidates, keys = [], []
        for phase in (1, 2, 3):
            raw = m[f"p_l{phase}"]
            amps, xs = trackers(summarize(np.where(raw >= 0, raw, np.nan), 15))
            candidates.extend(xs)
            keys.extend((phase, round(float(amp), 1)) for amp in amps)
        days.append(np.array(candidates))
    xs = np.concatenate(days, axis=1)
    xs = np.minimum(xs, total.clip(min=0))
    valid = np.isfinite(truth) & np.isfinite(total)
    prefix = valid[:DAY]
    ranked = []
    for i, x in enumerate(xs):
        # Nomination uses only aggregate power and requires repeated completed intervals.
        cycles = list(runs(x[:DAY] > 0))
        if len(cycles) < 4:
            continue
        lengths = np.array([b - a for a, b in cycles])
        regularity = np.median(np.abs(lengths - np.median(lengths))) / np.median(lengths)
        rank = len(cycles) / (1 + regularity)
        fit = measure(x[:DAY][prefix], truth[:DAY][prefix], "Fridge")
        profile = np.array(
            [keys[i][1], np.median(lengths), np.median(np.diff([a for a, _ in cycles]))]
        )
        ranked.append((i, rank, fit["energy_f1"], profile, fit))
    mask = valid[DAY:]
    result = {"candidates": len(ranked), "coverage": float(mask.mean())}
    for name, col in (("recurrence", 1), ("confirmed", 2)):
        winner = max(ranked, key=lambda r: r[col]) if ranked else None
        pred = xs[winner[0], DAY:] if winner else np.zeros(len(mask))
        result[name] = {
            "candidate": keys[winner[0]] if winner else None,
            **measure(pred[mask], truth[DAY:][mask], "Fridge"),
        }
    if split_phase:
        result["feedback_replay"] = query_replay(xs, truth, valid, ranked)
    refs = {}
    for meter in item["meters"][1:]:
        rows = [read_day(root / f"{day}-{meter}.bin")[1]["p"] for day in item["days"]]
        refs[meter] = np.concatenate(
            [summarize(np.where(values >= 0, values, np.nan), 15) for values in rows]
        )
    physical, profiles = audit_devices(xs, refs, np.isfinite(total), ranked, keys)
    result["physical_audit"] = physical
    donor = None
    if ranked:
        best = max(ranked, key=lambda r: r[2])
        fit = best[4]
        if (
            prefix.mean() >= 0.95
            and (fit["precision"] or 0) >= 0.75
            and (fit["recall"] or 0) >= 0.30
            and best[2] >= 0.45
        ):
            donor = best[3]
    return (
        result,
        donor,
        ranked,
        xs[:, DAY:][:, mask],
        truth[DAY:][mask],
        keys,
        profiles,
        xs,
        refs,
        np.isfinite(total),
    )


def retrieve(ranked, donors):
    matches = []
    for i, _, _, profile, _ in ranked:
        for home, verified in donors.items():
            distance = np.max(np.abs(np.log2(profile / verified)))
            if distance <= 1:
                matches.append((distance, i, home))
    return min(matches) if matches else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    manifest = json.loads((args.root / "manifest.json").read_text())
    pinned = (
        Path(__file__).resolve().parents[1] / "docs/work/2026-11-30-nilm-sequence/eco-manifest.json"
    )
    if manifest != json.loads(pinned.read_text()):
        raise ValueError("ECO manifest mismatch")
    frames = {home: evaluate(args.root, spec) for home, spec in manifest.items()}
    out = {}
    for home, (result, _, ranked, xs, truth, keys, _, full, refs, mains_valid) in frames.items():
        donors = {h: row[1] for h, row in frames.items() if h != home and row[1] is not None}
        match = retrieve(ranked, donors)
        pred = xs[match[1]] if match else np.zeros_like(truth)
        result["community"] = {
            "eligible_donors": list(donors),
            "matched_donor": match[2] if match else None,
            "candidate": keys[match[1]] if match else None,
            **measure(pred, truth, "Fridge"),
        }
        physical_donors = {
            f"{h}/{meter}": profile
            for h, row in frames.items()
            if h != home
            for meter, profile in row[6].items()
        }
        physical_match = retrieve(ranked, physical_donors)
        chosen = physical_match[1] if physical_match else None
        estimate = full[chosen, DAY:] if chosen is not None else np.zeros(full.shape[1] - DAY)
        displaced = np.roll(estimate.reshape(-1, DAY), 239, axis=1).ravel()
        physical_scores = {}
        for meter, ref in refs.items():
            keep = mains_valid[DAY:] & np.isfinite(ref[DAY:])
            common = keep & np.isfinite(displaced)
            physical_scores[meter] = {
                **measure(estimate[keep], ref[DAY:][keep], "Fridge"),
                "coverage": float(keep.mean()),
                "aligned_energy_f1_on_shift_mask": measure(
                    estimate[common], ref[DAY:][common], "Fridge"
                )["energy_f1"],
                "shifted_energy_f1": measure(displaced[common], ref[DAY:][common], "Fridge")[
                    "energy_f1"
                ],
            }
        result["physical_community"] = {
            "eligible_donors": list(physical_donors),
            "matched_donor": physical_match[2] if physical_match else None,
            "tracker": keys[chosen] if chosen is not None else None,
            "against_each_channel": physical_scores,
        }
        result["empty_library"] = measure(np.zeros_like(truth), truth, "Fridge")
        control, *_ = evaluate(args.root, manifest[home], split_phase=False)
        result["total_recurrence"] = control["recurrence"]
        result["total_confirmed"] = control["confirmed"]
        out[home] = result
    args.output.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
