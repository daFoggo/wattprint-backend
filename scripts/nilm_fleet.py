"""Train one pooled event classifier and measure aggregate-only adaptation on unseen homes.

Run from the repo root: python -m scripts.nilm_fleet --output <result.json>.
Local REFIT CSVs are inputs. The program does not open a database or register models.
"""

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

LABELS = ("Kettle", "Toaster")
FIT = (2, 3, 5, 6)
VALIDATE = 7
TEST = (8, 19)
CHANNELS = {
    2: ("Appliance8", "Appliance6"),
    3: ("Appliance9", "Appliance1"),
    5: ("Appliance8", "Appliance9"),
    6: ("Appliance7", "Appliance8"),
    7: ("Appliance9", "Appliance8"),
    8: ("Appliance9", "Appliance5"),
    19: ("Appliance5", "Appliance6"),
}
MIN_ON = {"Kettle": 1000, "Toaster": 200}
REPEATS = 3
MIN_VALIDATION_PRECISION = 0.85
STEP_SECONDS = 15


@dataclass(frozen=True)
class Episode:
    start: int
    end: int
    features: tuple[float, float, float, float, float]

    @property
    def watts(self) -> float:
        return self.features[3]


def episodes(watts: np.ndarray) -> list[Episode]:
    """Find short rise/return pairs. Unknown background cycles are candidates too."""
    delta = np.diff(watts, prepend=np.nan)
    finite = np.isfinite(watts)
    next_gap = np.minimum.accumulate(np.where(finite, len(watts), np.arange(len(watts)))[::-1])[
        ::-1
    ]
    out = []
    for start in np.flatnonzero(delta >= 350):
        stop = min(start + 33, next_gap[start], len(watts))
        if stop <= start + 2:
            continue
        up = delta[start]
        endings = np.arange(start + 2, stop)
        error = np.abs(delta[endings] + up)
        close = (delta[endings] <= -350) & (error <= max(100, up * 0.22))
        close &= np.abs(watts[endings] - watts[start - 1]) <= max(150, up * 0.25)
        if not close.any():
            continue
        end = int(endings[close][np.argmin(error[close])])
        shape = watts[start:end] - watts[start - 1]
        level = float(np.median(shape))
        spread = float(np.median(np.abs(shape - level)))
        if level >= 300 and spread <= level * 0.25:
            out.append(
                Episode(
                    int(start), end, (float(up), -float(delta[end]), end - start, level, spread)
                )
            )
    return out


def similar(a: Episode, b: Episode) -> bool:
    return abs(a.watts - b.watts) <= max(100, 0.14 * min(a.watts, b.watts)) and abs(
        a.features[2] - b.features[2]
    ) <= max(3, 0.45 * min(a.features[2], b.features[2]))


@dataclass(frozen=True)
class Profile:
    recurring: dict[str, list[Episode]]

    def supports(self, label: str, event: Episode) -> bool:
        return any(similar(anchor, event) for anchor in self.recurring.get(label, ()))


def disjoint(accepted: list[tuple[str, Episode, float]]):
    if not accepted:
        return
    used = np.zeros(max(event.end for _, event, _ in accepted), dtype=bool)
    for label, event, confidence in sorted(accepted, key=lambda item: -item[2]):
        section = slice(event.start, event.end)
        if confidence > 0 and not used[section].any():
            used[section] = True
            yield label, event, confidence


def adapt(events: list[tuple[str, Episode, float]]) -> Profile:
    """Only distinct events from the earlier unlabeled meter replay can confirm a pattern."""
    grouped = {label: [] for label in LABELS}
    for label, event, _ in disjoint(events):
        grouped[label].append(event)
    return Profile(
        {
            label: [a for a in items if sum(similar(a, b) for b in items) >= REPEATS]
            for label, items in grouped.items()
        }
    )


def allocate(
    watts: np.ndarray, accepted: list[tuple[str, Episode, float]]
) -> dict[str, np.ndarray]:
    """Reserve uncertain and conflicting power for residual Other, without double counting."""
    from app.modules.nilm.services.windows import balance

    apps = np.zeros((len(LABELS), len(watts)))
    for label, event, _ in disjoint(accepted):
        apps[LABELS.index(label), event.start : event.end] = event.watts
    apps[:, ~np.isfinite(watts)] = np.nan
    balanced, other = balance(watts, apps)
    return {**dict(zip(LABELS, balanced, strict=True)), "Other": other}


def read_house(root: Path, house: int, days: int, *, source: bool):
    import pandas as pd

    cols = ["Unix", "Aggregate", *CHANNELS[house], "Issues"]
    path = root / f"CLEAN_House{house}.csv"
    parts = []
    cutoff = None
    for chunk in pd.read_csv(path, usecols=cols, chunksize=150_000):
        if cutoff is None:
            cutoff = int(chunk["Unix"].iloc[0]) + days * 86400
        keep = chunk["Unix"] < cutoff
        if source:
            keep &= chunk["Issues"] == 0
        parts.append(chunk.loc[keep])
        if chunk["Unix"].iloc[-1] >= cutoff:
            break
    frame = pd.concat(parts).set_index("Unix").sort_index()
    frame.index = pd.to_datetime(frame.index, unit="s", utc=True)
    # This flag is derived from submeter readings. On a target it is scoring-only.
    scores = frame.pop("Issues").resample("15s", origin="epoch").max()
    frame = frame.where(np.isfinite(frame)).clip(upper=10_000)
    frame = frame.mask(frame.notna() & (frame < 5), 0).resample("15s", origin="epoch").mean()
    return frame.rename(columns=dict(zip(CHANNELS[house], LABELS, strict=True))).assign(
        Issues=scores
    )


def truth(event: Episode, samples: dict[str, np.ndarray]) -> str:
    """A labeled event needs a single strong plug match; ambiguity is a training label."""
    plausible = []
    for label, signal in samples.items():
        piece = signal[event.start : event.end]
        if not np.isfinite(piece).all():
            return ""
        power = float(np.median(piece))
        if power >= MIN_ON[label] and 0.72 * event.watts <= power <= 1.28 * event.watts:
            plausible.append(label)
    return plausible[0] if len(plausible) == 1 else "Unknown"


def train(source, validation):
    from sklearn.ensemble import RandomForestClassifier

    x, y = [], []
    for frame in source:
        samples = {label: frame[label].to_numpy() for label in LABELS}
        for event in episodes(frame["Aggregate"].to_numpy()):
            if label := truth(event, samples):
                x.append(event.features)
                y.append(label)
    if set(y) != {*LABELS, "Unknown"}:
        raise ValueError("Training inputs must contain both appliance labels and unknown events")
    model = RandomForestClassifier(n_estimators=150, min_samples_leaf=8, random_state=11, n_jobs=2)
    model.fit(x, y)

    vatts = validation["Aggregate"].to_numpy()
    candidates = episodes(vatts)
    counts = {str(k): y.count(k) for k in model.classes_}
    if not candidates:
        return model, {}, counts
    samples = {label: validation[label].to_numpy() for label in LABELS}
    labels = np.array([truth(event, samples) for event in candidates])
    probabilities = model.predict_proba([event.features for event in candidates])
    thresholds = {}
    for i, label in enumerate(model.classes_):
        if label not in LABELS:
            continue
        best = probabilities.argmax(axis=1) == i
        for threshold in (0.60, 0.70, 0.80, 0.90, 0.95):
            keep = best & (probabilities[:, i] >= threshold) & (labels != "")
            if keep.sum() >= 5 and np.mean(labels[keep] == label) >= MIN_VALIDATION_PRECISION:
                thresholds[label] = threshold
                break
    return model, thresholds, counts


def classify(model, thresholds, candidates):
    if not candidates:
        return []
    prob = model.predict_proba([event.features for event in candidates])
    out = []
    for event, row in zip(candidates, prob, strict=True):
        i = int(row.argmax())
        label = str(model.classes_[i])
        confidence = float(row[i])
        if confidence >= thresholds.get(label, math.inf):
            out.append((label, event, confidence))
    return out


def incumbent(frame, path):
    import torch

    from app.modules.nilm.services import engine, windows

    torch.set_num_threads(2)
    bundle = engine.load(path)
    series = windows.fill_short_gaps(frame["Aggregate"])
    starts = windows.window_starts(
        series.index, series.notna().to_numpy(), bundle.window, bundle.window // 2, False
    )
    # Bound memory on a many-week replay. Merge the full prediction sequence once.
    predictions = [
        bundle.predict(windows.model_inputs(series, starts[i : i + 128], bundle.window, "UTC"))
        for i in range(0, len(starts), 128)
    ]
    if not predictions:
        raise ValueError("No contiguous windows for the fallback")
    merged = windows.merge(len(frame), starts, bundle.window, np.concatenate(predictions))
    apps, other = windows.balance(series.to_numpy(), merged)
    return {**dict(zip(bundle.labels, apps, strict=True)), "Other": other}


def measure(pred: np.ndarray, true: np.ndarray, label: str) -> dict:
    pred_on = pred >= MIN_ON[label]
    true_on = true >= MIN_ON[label]
    return {
        "bins": len(true),
        "positive_bins": int(true_on.sum()),
        "estimated_on_bins": int(pred_on.sum()),
        "precision": float(np.mean(true_on[pred_on])) if pred_on.any() else None,
        "recall": float(np.mean(pred_on[true_on])) if true_on.any() else None,
        "energy_f1": float(2 * np.minimum(pred, true).sum() / max(pred.sum() + true.sum(), 1e-9)),
        "true_kwh": float(true.sum() * STEP_SECONDS / 3.6e6),
        "estimated_kwh": float(pred.sum() * STEP_SECONDS / 3.6e6),
    }


def evaluate(frame, model, thresholds, path, observe_days: int):
    import pandas as pd

    split = int(frame.index.searchsorted(frame.index[0] + pd.Timedelta(days=observe_days)))
    earlier = frame["Aggregate"].to_numpy()[:split]
    # Consume only the aggregate prefix. Scoring labels are read below, after predictions.
    prefix = classify(model, thresholds, episodes(earlier))
    profile = adapt(prefix)
    later = frame.iloc[split:]
    meter = later["Aggregate"].to_numpy()
    seen = classify(model, thresholds, episodes(meter))
    confirmed = [
        (label, event, score) for label, event, score in seen if profile.supports(label, event)
    ]
    variants = {
        "fleet": allocate(meter, seen),
        "adapted": allocate(meter, confirmed),
        "fallback": incumbent(later, path),
    }
    out = {
        "observe_start": str(frame.index[0]),
        "score_start": str(later.index[0]),
        "score_end": str(later.index[-1]),
        "prefix_confirmations": {label: len(profile.recurring[label]) for label in LABELS},
    }
    eligible = (later["Issues"].to_numpy() == 0) & np.isfinite(meter)
    common_bins = eligible & np.isfinite(variants["fallback"]["Other"])
    out["eligible_bins"] = int(eligible.sum())
    out["matched_fallback_bins"] = int(common_bins.sum())
    for name, output in variants.items():
        residual = np.maximum(meter - sum(output[label] for label in LABELS), 0)
        out[name] = {
            "unattributed_kwh_on_two_label_scope": float(
                residual[common_bins].sum() * STEP_SECONDS / 3.6e6
            )
        }
        for label in LABELS:
            target = later[label].to_numpy()
            mask = common_bins & np.isfinite(target)
            out[name][label] = measure(output[label][mask], target[mask], label)
    return out


def promotion(results: dict) -> dict:
    verdicts = {}
    for label in LABELS:
        home = list(results.values())
        adapted = [stats["adapted"][label] for stats in home]
        fallback = [stats["fallback"][label] for stats in home]
        ready = all(
            stats["positive_bins"] > 0 and (stats["precision"] or 0) >= 0.8 for stats in adapted
        )
        delta = float(
            np.mean(
                [a["energy_f1"] - b["energy_f1"] for a, b in zip(adapted, fallback, strict=True)]
            )
        )
        verdicts[label] = {"passes": ready and delta >= 0, "mean_energy_f1_delta": delta}
    return verdicts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=Path("dataset/CLEAN_REFIT_081116"))
    p.add_argument(
        "--fallback", type=Path, default=Path("dataset/models/nilm/house2/nilm_pipeline.pt")
    )
    p.add_argument("--days", type=int, default=42)
    p.add_argument("--observe-days", type=int, default=14)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if not 0 < args.observe_days < args.days:
        p.error("use 0 < observe-days < days")
    model, thresholds, counts = train(
        [read_house(args.data, h, args.days, source=True) for h in FIT],
        read_house(args.data, VALIDATE, args.days, source=True),
    )
    print("Frozen model:", counts, thresholds, flush=True)
    result = {
        "train_houses": FIT,
        "validation_house": VALIDATE,
        "test_houses": TEST,
        "training_events": counts,
        "thresholds": thresholds,
        "days": args.days,
        "observe_days": args.observe_days,
        "results": {},
    }
    for house in TEST:
        stats = evaluate(
            read_house(args.data, house, args.days, source=False),
            model,
            thresholds,
            args.fallback,
            args.observe_days,
        )
        result["results"][house] = stats
        print(house, json.dumps(stats), flush=True)
    result["promotion"] = promotion(result["results"])
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
