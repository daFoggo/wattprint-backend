"""Exploratory paired leave-home-out ECO modality and confirmation benchmark."""

import argparse
import json
from pathlib import Path

import numpy as np

from app.modules.nilm.services.windows import runs
from scripts.nilm_fired import read_day, summarize
from scripts.nilm_sense import measure
from scripts.nilm_sequence import features, read_eco

DAY = 5760
CUTS = (0.35, 0.5, 0.65, 0.8, 0.9, 0.95)


def eco_inputs(root, item):
    frame = read_eco(root, item)
    matrices = []
    for day in item["days"]:
        _, m = read_day(root / f"{day}-{item['meters'][0]}.bin")
        phase_p = np.column_stack([summarize(m[f"p_l{i}"], 15) for i in (1, 2, 3)])
        apparent = np.column_stack(
            [summarize(m[f"v_rms_l{i}"] * m[f"i_rms_l{i}"], 15) for i in (1, 2, 3)]
        )
        matrices.append(np.column_stack([phase_p, apparent]))
    base = features(frame.Aggregate.to_numpy(), (4, 16, 64))
    electrical = np.concatenate(matrices)
    # Preserve the two modalities for each phase when sorting by active power.
    phase_features = np.stack([features(electrical[:, i], (4, 16, 64)) for i in range(6)], axis=1)
    order = np.argsort(electrical[:, :3], axis=1, kind="stable")
    by_phase = np.take_along_axis(
        np.concatenate([phase_features[:, :3], phase_features[:, 3:]], axis=2),
        order[:, :, None],
        axis=1,
    )
    rich = np.column_stack([base, by_phase.reshape(len(base), -1)])
    ref = frame.Fridge.to_numpy()
    valid = np.isfinite(ref) & np.isfinite(rich).all(axis=1)
    return (base, rich), frame.Aggregate.to_numpy(), ref, valid


def score(watts, ref, outputs, mask, cutoff):
    p, y = outputs.T
    estimate = np.where(p >= cutoff, np.minimum(y * 300, np.maximum(watts, 0)), 0)
    return measure(estimate[mask], ref[mask], "Fridge")


def choose_cutoff(watts, ref, outputs, mask):
    if mask.sum() < DAY * 0.90:
        return None
    active = mask & (ref >= 40)
    intervals = sum(1 for a, b in runs(active) if b - a >= 2 and a > 0 and mask[a - 1])
    if intervals < 10 or (mask & ~active).sum() < 60:
        return None
    eligible = []
    for cutoff in CUTS:
        row = score(watts, ref, outputs, mask, cutoff)
        if (row["precision"] or 0) >= 0.75 and (row["recall"] or 0) >= 0.30:
            eligible.append((row["energy_f1"], cutoff))
    return max(eligible)[1] if eligible else None


def main():
    from sklearn.ensemble import ExtraTreesRegressor

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("eco", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.eco / "manifest.json").read_text())
    pinned_path = (
        Path(__file__).resolve().parents[1] / "docs/work/2026-11-30-nilm-sequence/eco-manifest.json"
    )
    if manifest != json.loads(pinned_path.read_text()):
        raise ValueError("ECO manifest differs from the fixed household, meter and date split")
    frames = {h: eco_inputs(args.eco, row) for h, row in manifest.items()}
    output = {}
    for held, (xs, watts, truth, valid) in frames.items():
        prefix = np.arange(len(truth)) < DAY
        test = valid & ~prefix
        row = {"test_coverage": float(test.sum() / (~prefix).sum())}
        for i, arm in enumerate(("total", "phase")):
            fit_x, fit_y = [], []
            for h, (inputs, _, ref, keep) in frames.items():
                if h == held:
                    continue
                chosen = np.flatnonzero(keep)[::4]
                fit_x.append(inputs[i][chosen])
                fit_y.append(np.column_stack([ref[chosen] >= 40, ref[chosen] / 300]))
            model = ExtraTreesRegressor(
                n_estimators=32, max_depth=15, min_samples_leaf=8, n_jobs=4, random_state=19
            ).fit(np.concatenate(fit_x), np.concatenate(fit_y))
            pred = np.full((len(truth), 2), np.nan)
            pred[valid] = model.predict(xs[i][valid])
            cutoff = choose_cutoff(watts, truth, pred, valid & prefix)
            row[arm] = {
                "fixed_0.5": score(watts, truth, pred, test, 0.5),
                "confirmed_threshold": cutoff,
                "confirmed": score(watts, truth, pred, test, cutoff)
                if cutoff is not None
                else None,
            }
        output[held] = row
        print(held, row["phase"]["confirmed_threshold"], flush=True)
    args.output.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
