"""Compare P, P/Q and P/Q/S for the same FIRED switched-load events."""

import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from scipy.signal import find_peaks
from sklearn.ensemble import ExtraTreesClassifier

from scripts.nilm_fired import DEV, FIT, TEST, read_day, summarize
from scripts.nilm_heating_context import OTHER

METERS = {
    "espresso": "powermeter15",
    "kettle": "powermeter16",
    "hairdryer": "powermeter17",
    "oven": "powermeter25",
}


def compact_folder(root, day):
    cache = root / f"{day}.npz"
    if cache.exists():
        with np.load(cache) as file:
            return file["mains"], file["plugs"]
    expected = datetime.fromisoformat(day).replace(tzinfo=ZoneInfo("Europe/Berlin")).timestamp()
    main, plugs = None, []
    for meter in ("smartmeter001", *METERS.values()):
        header, channels = read_day(root / f"{day}-{meter}.bin")
        if (header["t0"], header["sampleRate"], header["meta"]["meter"]) != (expected, 50, meter):
            raise ValueError(f"Misaligned FIRED day {day} {meter}")
        if meter == "smartmeter001":
            valid = np.logical_and.reduce([channels[f"s_l{i}"] > 0 for i in (1, 2, 3)])
            main = np.column_stack(
                [
                    summarize(
                        np.where(valid, sum(channels[f"{key}_l{i}"] for i in (1, 2, 3)), np.nan), 50
                    )
                    for key in ("p", "q", "s")
                ]
            )
        else:
            plugs.append(summarize(np.where(channels["s"] > 0, channels["p"], np.nan), 50))
    length = min(len(main), *(len(x) for x in plugs))
    if length < 0.95 * 86400:
        raise ValueError(f"Insufficient FIRED duration on {day}: {length} s")
    main = main[:length].astype(np.float32)
    reference = np.column_stack([x[:length] for x in plugs]).astype(np.float32)
    with cache.with_suffix(".tmp").open("wb") as file:
        np.savez_compressed(file, mains=main, plugs=reference)
    cache.with_suffix(".tmp").replace(cache)
    return main, reference


def rises(x):
    series = pd.Series(x)
    left = series.rolling(3).median().shift()
    right = series[::-1].rolling(3).median()[::-1]
    delta = (right - left).to_numpy()
    complete = series.rolling(6).count().shift(-2).to_numpy() == 6
    at, _ = find_peaks(np.where(complete, delta, 0), height=250, distance=8)
    return at, delta[at]


def make_rows(main, plugs):
    at, magnitude = rises(main[:, 0])
    refs = [rises(col) for col in plugs.T]
    records, labels, ids = [], [], []
    for t, power in zip(at, magnitude, strict=True):
        if t < 10 or t + 65 > len(main):
            continue
        clip = main[t - 10 : t + 65]
        if not np.isfinite(clip).all():
            continue
        claims = []
        nearby = False
        for i, (indices, changes) in enumerate(refs):
            left, right = indices.searchsorted([t - 3, t + 4])
            nearby |= left < right
            for j in range(left, right):
                if abs(power - changes[j]) <= max(75, 0.25 * changes[j]):
                    claims.append((i, j))
        values = clip - np.median(clip[:10], axis=0)
        rows = []
        for a, b in ((10, 13), (13, 20), (20, 30), (30, 45), (45, 75)):
            section = values[a:b]
            rows.extend([np.median(section, axis=0), np.std(section, axis=0)])
        records.append(np.stack(rows).T.flatten())
        ids.append(claims[0] if len(claims) == 1 else None)
        verified_background = not nearby and np.isfinite(plugs[t - 6 : t + 7]).all()
        labels.append(OTHER if verified_background else "")
    counts = {key: ids.count(key) for key in set(ids) if key is not None}
    for i, key in enumerate(ids):
        if key is not None and counts[key] == 1:
            labels[i] = tuple(METERS)[key[0]]
    return (
        np.array(records).reshape(-1, 30),
        np.asarray(labels, dtype=str),
        {key: len(r[0]) for key, r in zip(METERS, refs, strict=True)},
    )


def score(prediction, truth, evidence):
    result = {}
    for label in METERS:
        issued = prediction == label
        result[label] = {
            "reference_rises": evidence[label],
            "matchable": int((truth == label).sum()),
            "issued": int(issued.sum()),
            "confirmed": int((issued & (truth == label)).sum()),
            "contradicted": int((issued & (truth != "") & (truth != label)).sum()),
            "unverified": int((issued & (truth == "")).sum()),
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--compact-day")
    args = parser.parse_args()
    if args.compact_day:
        _, y = compact_folder(args.root, args.compact_day)
        print(args.compact_day, y.shape)
        return
    rows = {day: make_rows(*compact_folder(args.root, day)) for day in (*FIT, *DEV, *TEST)}
    result = {}
    for n, arm in ((10, "p"), (20, "p_q"), (30, "p_q_s")):
        xs = [x[labels != "", :n] for day in FIT for x, labels, _ in [rows[day]]]
        ys = [labels[labels != ""] for day in FIT for _, labels, _ in [rows[day]]]
        fit = ExtraTreesClassifier(
            n_estimators=96,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=15,
        ).fit(np.concatenate(xs), np.concatenate(ys))
        result[arm] = {}
        for day in (*DEV, *TEST):
            x, truth, refs = rows[day]
            p = fit.predict_proba(x[:, :n])
            names = fit.classes_[p.argmax(axis=1)]
            result[arm][day] = {
                str(cutoff): score(np.where(p.max(axis=1) >= cutoff, names, OTHER), truth, refs)
                for cutoff in (0.5, 0.7, 0.85)
            }
    args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
