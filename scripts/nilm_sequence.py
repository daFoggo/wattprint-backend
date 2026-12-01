"""Household-grouped paired comparison of causal REFIT power sequence models."""

import argparse
import json
import math
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from app.modules.nilm.services.windows import balance, fill_short_gaps, runs
from scripts import nilm_sense as source
from scripts.nilm_fired import read_day, summarize

LABELS = ("Fridge", "Kettle", "Washing Machine")
ON = np.array([source.MIN_ON[label] for label in LABELS])
SCALE = np.array([300.0, 2500.0, 2000.0])
ARMS = {"short": (4,), "multi": (4, 16, 64, 128)}
CUTOFFS = (0.35, 0.5, 0.65, 0.8, 0.9)


def features(watts: np.ndarray, widths: tuple[int, ...]) -> np.ndarray:
    p = pd.Series(watts, dtype=np.float32)
    columns = [p, p.diff()]
    for width in widths:
        window = p.rolling(width)
        lo, hi = window.min(), window.max()
        columns.extend([p - lo, hi - lo, window.mean() - lo, window.std(), p - p.shift(width - 1)])
    return np.column_stack(columns).astype(np.float32)


def predictions(watts, probability, watts_pred, thresholds):
    apps = np.where(probability >= thresholds, watts_pred, 0.0)
    valid = np.isfinite(probability).all(axis=1)
    apps[~valid] = np.nan
    scaled, other = balance(watts, apps.T)
    return scaled.T, other


def frame_data(frame, arm):
    watts = frame["Aggregate"].to_numpy()
    filled = fill_short_gaps(frame["Aggregate"]).to_numpy()
    x = features(filled, ARMS[arm])
    common = pd.Series(np.isfinite(filled)).rolling(max(ARMS["multi"])).sum().to_numpy()
    x[(common != max(ARMS["multi"])) | ~np.isfinite(watts)] = np.nan
    y = frame.reindex(columns=LABELS).to_numpy()
    return watts, x, y, frame["Issues"].eq(0).to_numpy()


def fit_model(frames, arm):
    from sklearn.ensemble import ExtraTreesRegressor

    xs, ys, supports = [], [], {}
    for home, frame in frames.items():
        _, x, y, quality = frame_data(frame, arm)
        valid = np.isfinite(x).all(axis=1) & np.isfinite(y).all(axis=1) & quality
        # Whole-home sampling bounds model size while preserving temporal feature context.
        idx = np.flatnonzero(valid)[::8]
        if not len(idx):
            continue
        xs.append(x[idx])
        ys.append(y[idx])
        supports[home] = len(idx)
    y = np.concatenate(ys)
    state = y >= ON
    model = ExtraTreesRegressor(
        n_estimators=40, max_depth=16, min_samples_leaf=8, n_jobs=4, random_state=17
    ).fit(np.concatenate(xs), np.column_stack([state, y.clip(min=0) / SCALE]))
    return model, supports


def infer(frame, arm, model):
    watts, x, y, quality = frame_data(frame, arm)
    valid = np.isfinite(x).all(axis=1)
    out = np.full((len(x), 6), np.nan)
    if valid.any():
        out[valid] = model.predict(x[valid])
    return watts, out[:, :3], out[:, 3:] * SCALE, y, quality


def score(inference, thresholds):
    watts, p, estimate, y, quality = inference
    actuated, _ = predictions(watts, p, estimate, thresholds)
    result = {}
    for i, (label, on) in enumerate(zip(LABELS, ON, strict=True)):
        recorded = np.isfinite(y[:, i]) & np.isfinite(watts) & quality
        valid = recorded & np.isfinite(actuated[:, i])
        if not recorded.any():
            continue
        truth = y[:, i]
        pred = actuated[:, i]
        on_intervals = sum(
            1 for a, b in runs(recorded & (truth >= on)) if b - a >= 2 and a > 0 and recorded[a - 1]
        )
        metrics = source.measure(pred[valid], truth[valid], label)
        result[label] = {
            **metrics,
            "reference_coverage": float(recorded.mean()),
            "coverage": float(valid.mean()),
            "on_intervals": on_intervals,
        }
    return result


def supported(rows):
    return [r for r in rows if r["reference_coverage"] >= 0.95 and r["on_intervals"] >= 10]


def passes(rows, count):
    return (
        len(rows) >= count
        and all(
            row["coverage"] >= 0.95
            and (row["precision"] or 0) >= 0.75
            and (row["recall"] or 0) >= 0.30
            for row in rows
        )
        and np.median([row["energy_f1"] for row in rows]) >= 0.45
    )


def select(validation):
    chosen = []
    for label in LABELS:
        for cutoff in CUTOFFS:
            rows = [r[label] for r in validation[str(cutoff)].values() if label in r]
            eligible = dev_eligible(rows)
            if passes(eligible, 2):
                chosen.append(cutoff)
                break
        else:
            chosen.append(None)
    return chosen


def dev_eligible(rows):
    return [
        dict(r, coverage=r["coverage"] / r["reference_coverage"])
        for r in rows
        if r["reference_coverage"] >= 0.90 and r["on_intervals"] >= 10
    ]


def verify_policy(inferred, thresholds):
    while True:
        cutoffs = [math.inf if x is None else x for x in thresholds]
        scored = {h: score(data, cutoffs) for h, data in inferred.items()}
        verified = [
            value
            if value is not None
            and passes(dev_eligible([r[label] for r in scored.values() if label in r]), 2)
            else None
            for label, value in zip(LABELS, thresholds, strict=True)
        ]
        if verified == thresholds:
            return verified, scored
        thresholds = verified


def read_refit(root, home, *, training):
    frame = source.read_house(root, home, 42, source=training)
    return frame.reindex(pd.date_range(frame.index[0], periods=42 * 5760, freq="15s"))


def read_eco(root, item):
    frames = []
    for day in item["days"]:
        parts = [read_day(root / f"{day}-{m}.bin") for m in item["meters"]]
        t0 = datetime.fromisoformat(day).replace(tzinfo=ZoneInfo("Europe/Zurich")).timestamp()
        for (header, _), meter in zip(parts, item["meters"], strict=True):
            if (header["t0"], header["sampleRate"], header["length"], header["meta"]["meter"]) != (
                t0,
                1,
                86400,
                meter,
            ):
                raise ValueError(f"ECO day not aligned: {day} {meter}")
        watts = parts[0][1]["p"]
        valid_mains = (watts >= 0) & np.isfinite(watts)
        cooling = [summarize(np.where(p["p"] >= 0, p["p"], np.nan), 15) for _, p in parts[1:]]
        frame = pd.DataFrame(
            {
                "Aggregate": summarize(np.where(valid_mains, watts, np.nan), 15),
                "Fridge": sum(cooling),
                "Issues": 0,
            }
        )
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--eco", type=Path)
    args = parser.parse_args()
    root = Path("dataset/CLEAN_REFIT_081116")
    fit = {h: read_refit(root, h, training=True) for h in source.FIT}
    validation = {h: read_refit(root, h, training=False) for h in source.VALIDATE}
    dev = {}
    models = {}
    for arm in ARMS:
        model, supports = fit_model(fit, arm)
        inferred = {h: infer(f, arm, model) for h, f in validation.items()}
        tables = {str(c): {h: score(data, c) for h, data in inferred.items()} for c in CUTOFFS}
        thresholds, confirmed = verify_policy(inferred, select(tables))
        rank = np.mean([r["energy_f1"] for rows in tables["0.5"].values() for r in rows.values()])
        dev[arm] = {
            "fit_samples_by_home": supports,
            "validation": tables,
            "thresholds": thresholds,
            "confirmed_policy_validation": confirmed,
            "mean_shadow_energy_f1": float(rank),
        }
        models[arm] = model
    selected = max(
        ARMS,
        key=lambda arm: (
            sum(v is not None for v in dev[arm]["thresholds"]),
            dev[arm]["mean_shadow_energy_f1"],
        ),
    )
    result = {"development": dev, "selected": selected}
    print(selected, dev[selected]["thresholds"], flush=True)
    if args.eco:
        manifest = json.loads((args.eco / "manifest.json").read_text())
        thresholds = np.array([math.inf if x is None else x for x in dev[selected]["thresholds"]])
        if set(manifest) != set("123456"):
            raise ValueError("ECO manifest must contain each of six homes")
        expected = (("p1", "p7"), ("p4", "p6"), ("p5", "p2"), ("p1", "p5"), ("p5",), ("p6",))
        starts = (
            "2012-06-08",
            "2012-06-08",
            "2013-01-03",
            "2012-07-04",
            "2012-07-04",
            "2012-07-04",
        )
        for house, item in manifest.items():
            meters = [f"h{house}-{m}" for m in ("sm", *expected[int(house) - 1])]
            days = pd.DatetimeIndex(item["days"])
            if item["meters"] != meters or not days.equals(
                pd.date_range(starts[int(house) - 1], periods=5)
            ):
                raise ValueError(f"ECO manifest disagrees with fixed protocol for H{house}")
        external = {}
        for house, item in manifest.items():
            data = infer(read_eco(args.eco, item), selected, models[selected])
            external[house] = {"frozen": score(data, thresholds), "shadow": score(data, 0.5)}
        eligible = supported(
            [row["frozen"]["Fridge"] for row in external.values() if "Fridge" in row["frozen"]]
        )
        result.update(manifest=manifest, external=external, promotion=bool(passes(eligible, 3)))
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
