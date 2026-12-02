"""Offline community trace retrieval from continuous mains, with an equal-energy control."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_closing
from scipy.signal import correlate

from app.modules.nilm.services.windows import runs
from scripts import nilm_generalization as g
from scripts import nilm_sense as s


def first_cycle(watts, label):
    on = watts >= s.MIN_ON[label]
    if label in ("Washing Machine", "Dishwasher"):
        on = binary_closing(np.pad(on, 21), structure=np.ones(21))[21:-21]
    for start, end in runs(on):
        if start < 2 or end + 2 > len(watts) or not 2 <= end - start <= 480:
            continue
        window = watts[start - 2 : end + 2]
        if (
            np.isfinite(window).all()
            and max(window[0:2].max(), window[-2:].max()) < s.MIN_ON[label]
        ):
            return np.r_[0, 0, window[2:-2], 0, 0]
    return None


def rolling_sum(x, width):
    sums = np.r_[0.0, x.cumsum(dtype=float)]
    return sums[width:] - sums[:-width]


def candidates(watts, library, rectangle):
    valid = np.isfinite(watts) & (watts >= 0)
    x = np.where(valid, watts, 0.0)
    matches = []
    for label, trace in library:
        if len(trace) > len(x):
            continue
        centered = trace - trace.mean()
        energy = centered @ centered
        if rectangle:
            trace = np.r_[0, 0, np.full(len(trace) - 4, trace[2:-2].mean()), 0, 0]
        width = len(trace)
        sx = rolling_sum(x, width)
        offset = np.maximum(0, sx / width - trace.mean())
        # Squared error under the best non-negative constant background.
        error = (
            rolling_sum(x * x, width)
            - 2 * correlate(x, trace, mode="valid", method="auto")
            + trace @ trace
            - 2 * offset * (sx - trace.sum())
            + width * offset * offset
        ) / energy
        ok = (rolling_sum(valid, width) == width) & (error <= 0.25)
        for a, b in runs(ok):
            i = a + int(np.argmin(error[a:b]))
            matches.append((float(error[i]), i + 2, label, trace[2:-2]))
    return matches


def predict(watts, library, rectangle):
    output = {label: np.zeros(len(watts)) for label in s.LABELS}
    occupied = np.zeros(len(watts), dtype=bool)
    for _, start, label, values in sorted(
        candidates(watts, library, rectangle), key=lambda m: (m[0], m[1], m[2])
    ):
        region = slice(start, start + len(values))
        if not occupied[region].any():
            output[label][region] = np.minimum(values, watts[region])
            occupied[region] = True
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("refit", "plegma", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    library, provenance = [], []
    for home in s.FIT:
        frame = s.read_house(args.refit, home, 14, source=True)
        for label in s.LABELS:
            if label in frame and isinstance(s.CHANNELS[home][label], str):
                trace = first_cycle(frame[label].to_numpy(), label)
                if trace is not None:
                    library.append((label, trace))
                    provenance.append([home, label, len(trace) - 4])
    results = {}
    for domain, homes in (("REFIT", s.TEST), ("Plegma", g.PLEGMA_MONTHS)):
        for home in homes:
            frame = (
                s.read_house(args.refit, home, 14, source=True).iloc[: g.OBSERVE]
                if domain == "REFIT"
                else g.read_plegma(args.plegma, home).iloc[: g.OBSERVE]
            )
            valid = frame.Issues.eq(0).to_numpy()
            watts = np.where(valid, frame.Aggregate.to_numpy(), np.nan)
            arms = {}
            for name in ("rectangle", "trace"):
                pred = predict(watts, library, name == "rectangle")
                rows = {}
                for label in s.LABELS:
                    if label not in frame:
                        continue
                    ref = frame[label].to_numpy()
                    keep = np.isfinite(ref) & (ref >= 0) & np.isfinite(watts) & (watts >= 0)
                    intervals = sum(
                        1
                        for a, b in runs(keep & (ref >= s.MIN_ON[label]))
                        if b - a >= 2 and a > 0 and keep[a - 1]
                    )
                    rows[label] = {
                        **s.measure(pred[label][keep], ref[keep], label),
                        "coverage": float(keep.sum() / g.OBSERVE),
                        "on_intervals": intervals,
                    }
                arms[name] = rows
            results[f"{domain}-{home}"] = arms
    args.output.write_text(
        json.dumps({"library": provenance, "homes": results}, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
