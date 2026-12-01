"""X1: audit of the E0 measurement from its cache (no zip is opened).

    uv run --with pyarrow python -m scripts.nilm_limit_audit CACHE E0_RESULTS OUTPUT

CACHE = dataset/external/enertalk/e0_cache/analysed.pkl, E0_RESULTS = the E0 results.json,
OUTPUT = docs/work/2026-12-02-nilm-limit/x1_audit.json

Reads: analysed.pkl written by scripts/nilm_e0.py (a trusted local file) and E0 results.json.
"""

import argparse
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from scripts import nilm_e0 as e0
from scripts import nilm_limit as lim

FACTORS = (0.1, 0.2, 0.3, 0.5)
NEIGHBOUR_S = 10.0


def plug_stats(p: np.ndarray, valid: np.ndarray) -> dict:
    """Duty cycle (share of valid seconds ON >= 15 W) and ON power of one plug."""
    q = p[valid]
    on = q[np.nan_to_num(q) >= e0.ON_W]
    return {
        "valid_seconds": int(valid.sum()),
        "duty": float(len(on) / max(len(q), 1)),
        "on_median_w": float(np.median(on)) if len(on) else None,
        "on_p95_w": float(np.percentile(on, 95)) if len(on) else None,
    }


def runs_per_true(true_runs: np.ndarray, starts: np.ndarray) -> np.ndarray:
    """Detector runs that start inside each true run [start, end)."""
    starts = np.sort(starts)
    return np.searchsorted(starts, true_runs[:, 1], "left") - np.searchsorted(
        starts, true_runs[:, 0], "left"
    )


def spread(values: np.ndarray) -> dict:
    if not len(values):
        return {"n": 0}
    q = np.percentile(values, [10, 50, 90])
    return {"n": int(len(values)), "p10": float(q[0]), "p50": float(q[1]), "p90": float(q[2])}


def neighbour_share(t: np.ndarray, others: np.ndarray, window: float = NEIGHBOUR_S) -> float | None:
    """Share of the events with an edge of another plug within +-window s."""
    if not len(t):
        return None
    others = np.sort(others)
    near = np.searchsorted(others, t + window, "right") - np.searchsorted(others, t - window)
    return float(np.mean(near > 0))


def day_runs(p: np.ndarray) -> np.ndarray:
    """E0 true runs, day by day over the joined valid days."""
    parts = [
        e0.gt_runs(p[k * lim.DAY : (k + 1) * lim.DAY]) + k * lim.DAY
        for k in range(len(p) // lim.DAY)
    ]
    return np.concatenate(parts) if parts else np.empty((0, 2), dtype=int)


def plug_edges(p: np.ndarray, theta: float) -> lim.pd.DataFrame:
    parts = []
    for k in range(len(p) // lim.DAY):
        e = lim.edges(p[k * lim.DAY : (k + 1) * lim.DAY], 1.0, theta, lim.TRUTH_SETTLE)
        parts.append(e.assign(t=e["t"] + k * lim.DAY))
    return pd.concat(parts, ignore_index=True)


def ups_by_factor(p: np.ndarray, on_p95: float | None) -> dict:
    """True up events of one plug for each theta_X factor (X2 may change 0.2)."""
    thetas = {f: max(lim.THETA_FLOOR, f * (on_p95 or 0.0)) for f in FACTORS}
    return {str(f): int((plug_edges(p, th)["dp"] > 0).sum()) for f, th in thetas.items()}


def audit_home(house: int, home: dict, a: dict, results: dict) -> dict:
    p, valid = a["plug_p"], a["valid"]
    out = {
        "plugs": home["plugs"],
        "scored": home["scored"],
        "valid_days": home["check"]["valid_days"],
    }
    theta = {n: lim.theta_x(p[:, j]) for j, n in enumerate(home["plugs"])}
    edge = {
        n: plug_edges(p[:, j], theta[n]) for j, n in enumerate(home["plugs"]) if n in lim.CLASS_LIST
    }
    out["plug_stats"] = {n: plug_stats(p[:, j], valid) for j, n in enumerate(home["plugs"])}
    out["theta_x"] = theta
    out["edges"] = {}
    for n, e in edge.items():
        j = home["plugs"].index(n)
        others = np.concatenate([x["t"].to_numpy() for m, x in edge.items() if m != n] or [[]])
        ups = e[e["dp"] > 0]
        out["edges"][n] = {
            "up": int(len(ups)),
            "down": int((e["dp"] < 0).sum()),
            "balance": float(abs(len(ups) - (e["dp"] < 0).sum()) / max(len(ups), 1)),
            "up_neighbour_share": neighbour_share(ups["t"].to_numpy(), others),
            "by_factor": ups_by_factor(p[:, j], out["plug_stats"][n]["on_p95_w"]),
        }
    out["pairs"] = {}
    for arm, entry in results["arms"].items():
        ci = entry["selected"]
        runs, assigned = a["runs"][arm, ci], None
        assigned = e0.attribute(runs, p, valid) if len(runs) else np.zeros(0, dtype=int)
        for n in home["scored"] + [m for m in e0.EXTRA if m in home["plugs"]]:
            j = home["plugs"].index(n)
            key = f"{house:02d}/{n}"
            true = day_runs(p[:, j])
            mine = runs[assigned == j]
            sc = entry["configs"][ci]["pairs"].get(key) or entry["configs"][ci]["tv"].get(key)
            ctl = entry["control"].get(key)
            row = {
                "gt_runs": int(len(true)),
                "assigned": int(len(mine)),
                "assigned_per_true": float(len(mine) / len(true)) if len(true) else None,
                "detector_runs_per_true": spread(runs_per_true(true, runs["start"].to_numpy())),
                "true_run_s": spread((true[:, 1] - true[:, 0]).astype(float)),
                "assigned_run_s": spread((mine["end"] - mine["start"]).to_numpy()),
            }
            if sc and ctl:
                row |= {
                    "coverage": sc["coverage"],
                    "control_coverage": ctl["coverage"],
                    "coverage_gap": (sc["coverage"] or 0) - (ctl["coverage"] or 0),
                }
            out["pairs"].setdefault(key, {})[arm] = row
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("e0_results", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    homes, _, analysed = pickle.loads(args.cache.read_bytes())
    if not set(homes) <= set(e0.DEV_HOMES):
        raise PermissionError(f"cache holds homes outside the development homes: {sorted(homes)}")
    results = json.loads(args.e0_results.read_text(encoding="utf-8"))
    out = {f"{h:02d}": audit_home(h, homes[h], analysed[h], results) for h in homes}
    args.output.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
