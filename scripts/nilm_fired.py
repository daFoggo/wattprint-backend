"""Compare time resolution and electrical inputs on aligned Annoticity FIRED day files."""

import argparse
import json
import struct
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

FIT = ("2020-07-22", "2020-07-23", "2020-07-25")
DEV = ("2020-07-26",)
TEST = ("2020-07-28", "2020-07-29")
METERS = ("smartmeter001", "powermeter09", "powermeter16")
ARMS = ("p_15s", "p_1s", "pqs_1s")
ON = np.array([30, 1000])


def read_day(path: Path) -> tuple[dict, dict[str, np.ndarray]]:
    with path.open("rb") as file:
        raw = file.read(4)
        if len(raw) != 4:
            raise ValueError(f"{path}: incomplete header")
        size = struct.unpack("<I", raw)[0]
        if not 0 < size <= 65536:
            raise ValueError(f"{path}: invalid header length")
        header = json.loads(file.read(size))
    offset = (size + 7) // 4 * 4
    length, measures = header["length"], header["measures"]
    if length <= 0 or not measures or len(set(measures)) != len(measures):
        raise ValueError(f"{path}: invalid channel definition")
    expected = offset + 4 * length * len(measures)
    if path.stat().st_size != expected:
        raise ValueError(f"{path}: invalid channel payload size")
    data = np.memmap(path, dtype="<f4", mode="r", offset=offset, shape=(len(measures), length))
    return header, dict(zip(measures, data, strict=True))


def summarize(values: np.ndarray, width: int) -> np.ndarray:
    """Only average complete blocks. NaNs propagate to the block."""
    usable = len(values) // width * width
    return values[:usable].reshape(-1, width).mean(axis=1, dtype=np.float64)


def feature_matrix(seconds: np.ndarray, arm: str) -> np.ndarray:
    usable = len(seconds) // 15 * 15
    values = seconds[:usable].reshape(-1, 15, 3)
    means = values.mean(axis=1)
    if arm == "p_15s":
        features = means[:, :1]
    else:
        inputs = values[:, :, :1] if arm == "p_1s" else values
        features = np.column_stack(
            [inputs.mean(1), inputs.min(1), inputs.max(1), inputs.std(1), inputs[:, -1]]
        )
    # Each prediction uses the current completed 15-second bin and three previous bins.
    return np.column_stack([features[i : len(features) - 3 + i] for i in range(4)])


def check_coverage(day: str, coverage: dict, lengths: list[int]) -> None:
    expected, paired, valid = (coverage[key] for key in ("expected", "paired", "valid"))
    if not 0.95 * 5757 <= valid <= paired <= expected == 5757 or any(
        length != valid for length in lengths
    ):
        raise ValueError(f"{day}: invalid or insufficient common coverage {coverage}")


def load(root: Path, day: str) -> tuple[dict[str, np.ndarray], np.ndarray, dict]:
    cached = root / f"{day}.npz"
    if cached.exists():
        with np.load(cached) as file:
            x, y = {arm: file[arm] for arm in ARMS}, file["y"]
            coverage = json.loads(file["coverage"].item())
        check_coverage(day, coverage, [len(y), *(len(frame) for frame in x.values())])
        return x, y, coverage
    parts = [read_day(root / f"{day}-{meter}.bin") for meter in METERS]
    expected_start = datetime.fromisoformat(day).replace(tzinfo=ZoneInfo("Europe/Berlin"))
    for (header, _), meter in zip(parts, METERS, strict=True):
        if (
            header["t0"] != expected_start.timestamp()
            or header["sampleRate"] != 50
            or header["meta"]["meter"] != meter
        ):
            raise ValueError(f"{day}: incorrect meter, time origin or sampling rate")
    length = min(h["length"] for h, _ in parts)
    mains = parts[0][1]
    phase_power = np.column_stack([mains[f"s_l{i}"][:length] for i in (1, 2, 3)])
    valid = np.all(np.isfinite(phase_power) & (phase_power > 0), axis=1)
    seconds = []
    for measure in ("p", "q", "s"):
        total = sum(mains[f"{measure}_l{i}"][:length] for i in (1, 2, 3))
        seconds.append(summarize(np.where(valid, total, np.nan), 50))
    targets = []
    for _, plug in parts[1:]:
        active, apparent = plug["p"][:length], plug["s"][:length]
        targets.append(summarize(np.where(apparent > 0, active, np.nan), 750))
    y = np.column_stack(targets)[3:].clip(min=0)
    frames = {arm: feature_matrix(np.column_stack(seconds), arm) for arm in ARMS}
    common = np.isfinite(y).all(axis=1)
    for x in frames.values():
        common &= np.isfinite(x).all(axis=1)
    coverage = {"expected": 5757, "paired": len(y), "valid": int(common.sum())}
    check_coverage(day, coverage, [int(common.sum())])
    return {arm: x[common] for arm, x in frames.items()}, y[common], coverage


def scores(pred: np.ndarray, actual: np.ndarray) -> dict:
    out = {}
    for label, estimate, truth, threshold in zip(
        ("fridge", "kettle"), pred.T, actual.T, ON, strict=True
    ):
        positives = truth >= threshold
        predicted = estimate >= threshold
        tp = int(np.sum(positives & predicted))
        estimated_on, actual_on = int(predicted.sum()), int(positives.sum())
        total = float(estimate.sum() + truth.sum())
        out[label] = {
            "actual_on_bins": actual_on,
            "predicted_on_bins": estimated_on,
            "precision": tp / estimated_on if estimated_on else None,
            "recall": tp / actual_on if actual_on else None,
            "energy_f1": float(2 * np.minimum(estimate, truth).sum() / total) if total else None,
            "true_kwh": float(truth.sum() / 240000),
            "estimated_kwh": float(estimate.sum() / 240000),
        }
    return out


def main() -> None:
    from sklearn.ensemble import RandomForestRegressor

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    evaluation = TEST if args.final else DEV
    fit = [load(args.root, day) for day in FIT]
    test = {day: load(args.root, day) for day in evaluation}
    out = {
        "fit_days": FIT,
        "coverage": dict(zip(FIT, [c for _, _, c in fit], strict=True)),
        "evaluated": {},
    }
    out["coverage"].update({day: c for day, (_, _, c) in test.items()})
    for arm in ARMS:
        out["evaluated"][arm] = {}
        model = RandomForestRegressor(
            n_estimators=100, min_samples_leaf=5, max_depth=14, n_jobs=2, random_state=17
        )
        model.fit(
            np.concatenate([x[arm] for x, _, _ in fit]), np.concatenate([y for _, y, _ in fit])
        )
        for day, (x, y, _) in test.items():
            pred = model.predict(x[arm]).clip(min=0)
            out["evaluated"][arm][day] = {"bins": len(y), **scores(pred, y)}
    args.output.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
