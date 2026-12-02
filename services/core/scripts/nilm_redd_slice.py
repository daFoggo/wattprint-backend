"""Audit timing and coverage of the compact REDD slice."""

import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from scripts.nilm_fired import read_day, summarize


def align_day(values, start, period):
    """Place uniform meter samples on a local-day seconds grid, preserving gaps."""
    grid = np.full(86400, np.nan)
    expanded = np.repeat(values, period)
    end = start + len(expanded)
    left, right = max(start, 0), min(end, len(grid))
    if left < right:
        grid[left:right] = expanded[left - start : right - start]
    return summarize(grid, 15)


def load_day(root, day, meter):
    header, channels = read_day(root / f"{day}-{meter}.bin")
    if (header["meta"]["day"], header["meta"]["meter"]) != (day, meter):
        raise ValueError(f"{day} {meter}: inconsistent header")
    period = round(1 / header["sampleRate"])
    if period not in (1, 2, 3, 4) or not np.isclose(header["sampleRate"], 1 / period):
        raise ValueError(f"{day} {meter}: unsupported sample rate")
    start = datetime.fromisoformat(day).replace(tzinfo=ZoneInfo("America/New_York")).timestamp()
    offset = header["t0"] - start
    if not 0 <= offset < 86400 or offset != int(offset):
        raise ValueError(f"{day} {meter}: unexpected start offset")
    if meter.endswith("-mains"):
        columns = [channels["s_l1"], channels["s_l2"]]
    else:
        columns = [channels["s"]]
    return np.stack(
        [align_day(np.where(col >= 0, col, np.nan), int(offset), period) for col in columns]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    coverage = {}
    for home, row in json.loads(args.manifest.read_text()).items():
        coverage[home] = {}
        for day in row["days"]:
            masks = {
                meter: np.isfinite(load_day(args.root, day, meter)).all(axis=0)
                for meter in row["meters"]
            }
            mains = masks[f"h{home}-mains"]
            coverage[home][day] = {
                m: round(float((mains & mask).mean()), 4) for m, mask in masks.items()
            }
    args.out.write_text(json.dumps(coverage, indent=2) + "\n")


if __name__ == "__main__":
    main()
