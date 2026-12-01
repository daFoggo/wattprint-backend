"""Evaluate community allocation and the unassigned active power on ECO."""

import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from app.modules.nilm.services.windows import balance, runs
from scripts.nilm_fired import read_day, summarize
from scripts.nilm_redd_discovery import DAY, PREFIX, amplitude_bank, predict, repeat_profile

ON = {"cooling": 40, "coffee": 200, "kettle": 500, "microwave": 400}


def channels(root, day, meter, names, *, step=15):
    header, values = read_day(root / f"{day}-{meter}.bin")
    start = datetime.fromisoformat(day).replace(tzinfo=ZoneInfo("Europe/Zurich")).timestamp()
    if (header["t0"], header["sampleRate"], header["length"], header["meta"]["meter"]) != (
        start,
        1,
        86400,
        meter,
    ):
        raise ValueError(f"{day} {meter}: incompatible ECO data")
    return [summarize(np.where(values[name] >= 0, values[name], np.nan), step) for name in names]


def state(track, ref, keep, threshold):
    active = (ref >= threshold) & keep
    prediction = track & keep
    tp = int((active & prediction).sum())
    true, issued = int(active.sum()), int(prediction.sum())
    return {
        "recall": tp / true if true else None,
        "precision": tp / issued if issued else None,
        "f1": 2 * tp / (true + issued) if true + issued else 0,
        "positive_bins": true,
        "positive_runs": sum(1 for left, _ in runs(active) if left and keep[left - 1]),
    }


def verify_sources(refs, tracks, repeat, valid):
    known = {}
    for meter, (label, ref) in refs.items():
        truth = ref[:PREFIX]
        keep = valid[:PREFIX] & np.isfinite(truth)
        if keep.mean() < 0.90:
            continue
        options = []
        for key in repeat:
            fit = state(tracks[key][:PREFIX], truth, keep, ON[label])
            if (
                fit["positive_runs"] >= 4
                and (fit["recall"] or 0) >= 0.30
                and (fit["precision"] or 0) >= 0.75
            ):
                options.append((fit["f1"], key))
        if options:
            known[meter] = (label, max(options)[1])
    return known


def allocate(total, profiles, tracks, named):
    estimated = np.zeros((len(ON), len(total)))
    by_label = {label: row for row, label in enumerate(ON)}
    for key, label in named.items():
        power = np.exp(profiles[key][0] * 0.09)
        values = power * tracks[key][PREFIX:]
        row = by_label[label]
        estimated[row] = np.maximum(estimated[row], values)
    estimated[:, ~np.isfinite(total)] = np.nan
    named_watts, other = balance(total, estimated)
    return dict(zip(ON, named_watts, strict=True)), other


def excess_stats(total, estimated, known_reference, keep):
    if not keep.any():
        return {
            "overallocated_mae_w": None,
            "underallocated_mae_w": None,
            "other_mae_w": None,
            "unassigned_kwh": None,
        }
    delta = estimated[keep] - known_reference[keep]
    return {
        "overallocated_mae_w": float(np.maximum(delta, 0).mean()),
        "underallocated_mae_w": float(np.maximum(-delta, 0).mean()),
        "other_mae_w": float(np.abs(delta).mean()),
        "unassigned_kwh": float(np.sum(total[keep] - estimated[keep]) * 15 / 3.6e6),
    }


def evaluate(total, refs, profiles, tracks, repeat, library, phase_valid):
    refs = {meter: (label, ref[PREFIX:]) for meter, (label, ref) in refs.items()}
    measured = np.stack([ref for _, ref in refs.values()])
    keep = np.isfinite(total) & np.isfinite(measured).all(axis=0)
    measured_sum = measured.sum(axis=0)
    mismatch = keep & (measured_sum > total)
    keep &= ~mismatch
    named = predict(repeat, library, margin=0.20)
    assigned, other = allocate(total, profiles, tracks, named)
    forced = {
        key: min((float(np.max(np.abs(vector - example))), label) for label, example in library)[1]
        for key, vector in repeat.items()
        if library
    }
    force_assigned, _ = allocate(total, profiles, tracks, forced)
    result = {
        "predicted_tracks": len(named),
        "unnamed_tracks": len(tracks) - len(named),
        "credible_coverage": float(keep.mean()),
        "phase_coverage": float(phase_valid.mean()),
        "scored_bins_without_phase": int((keep & ~phase_valid).sum()),
        "reference_above_mains_bins": int(mismatch.sum()),
        "named_labels": sorted(set(named.values())),
        "named_labels_without_reference": sorted(
            set(named.values()) - {k for k, _ in refs.values()}
        ),
        "max_balance_error_w": float(np.nanmax(np.abs(sum(assigned.values()) + other - total))),
        "residual_arms": {
            "community": excess_stats(total, sum(assigned.values()), measured_sum, keep),
            "empty": excess_stats(total, np.zeros_like(total), measured_sum, keep),
            "forced_nearest": excess_stats(total, sum(force_assigned.values()), measured_sum, keep),
        },
        "meters": {},
        "class_sum": {},
    }
    for label, estimate in assigned.items():
        values = [ref for k, ref in refs.values() if k == label]
        if values:
            truth = np.sum(values, axis=0)
            valid = np.isfinite(truth) & np.isfinite(total)
            result["class_sum"][label] = {
                **state(estimate >= ON[label], truth, valid, ON[label]),
                "coverage": float(valid.mean()),
            }
    for meter, (label, ref) in refs.items():
        meter_valid = np.isfinite(total) & np.isfinite(ref)
        target = (ref >= ON[label]) & keep
        reference_off = (ref < ON[label]) & keep
        for peer, (peer_label, values) in refs.items():
            if peer != meter:
                target &= values < ON[peer_label]
                reference_off &= values < ON[peer_label]
        withheld = predict(repeat, [(lab, x) for lab, x in library if lab != label], margin=0.20)
        withheld_named, _ = allocate(total, profiles, tracks, withheld)
        assigned_with_held_out = sum(withheld_named.values())
        result["meters"][meter] = {
            "class": label,
            "coverage": float(meter_valid.mean()),
            **state(assigned[label] >= ON[label], ref, meter_valid, ON[label]),
            "all_measured_off_bins": int(reference_off.sum()),
            "withheld_mean_named_w_when_all_measured_off": (
                float(assigned_with_held_out[reference_off].mean()) if reference_off.any() else None
            ),
            "isolated_on_bins": int(target.sum()),
            "withheld_mean_named_w": float(assigned_with_held_out[target].mean())
            if target.any()
            else None,
        }
    return result


def load(root, item):
    mains = np.array(
        [channels(root, day, item["mains"], ("p", "p_l1", "p_l2", "p_l3")) for day in item["days"]]
    )
    total = mains[:, 0].ravel()
    valid = np.isfinite(mains).all(axis=1).ravel()
    legs = np.where(valid.reshape(-1, 1, DAY), mains[:, 1:], np.nan)
    profiles, tracks = amplitude_bank(legs, (0, 1, 2, 3))
    repeat = {
        key: vector
        for key, p in profiles.items()
        if (vector := repeat_profile(p, tracks[key], valid)) is not None
    }
    refs = {}
    unavailable = []
    for meter, label in item["plugs"].items():
        paths = [root / f"{day}-{meter}.bin" for day in item["days"]]
        if not all(path.is_file() for path in paths):
            unavailable.append(meter)
            continue
        refs[meter] = (
            label,
            np.concatenate([channels(root, day, meter, ("p",))[0] for day in item["days"]]),
        )
    known = verify_sources(refs, tracks, repeat, valid)
    return total, refs, profiles, tracks, repeat, known, unavailable, valid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "manifest", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    homes = {key: load(args.root, item) for key, item in manifest.items()}
    output = {}
    for home, (total, refs, profiles, tracks, repeat, known, unavailable, valid) in homes.items():
        sources = [
            (h, meter, label, other[4][key])
            for h, other in homes.items()
            if h != home
            for meter, (label, key) in other[5].items()
        ]
        score = evaluate(
            total[PREFIX:],
            refs,
            profiles,
            tracks,
            repeat,
            [(lab, x) for _, _, lab, x in sources],
            valid[PREFIX:],
        )
        output[home] = {
            **score,
            "sources": [s[:3] for s in sources],
            "unavailable": unavailable,
            "donations": [key for key in known],
        }
    args.out.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
