"""E0: detection and run-linking ceilings on the five ENERTALK development homes.

    uv run --with pyarrow python -m scripts.nilm_e0 dataset/external/enertalk/zips \
        docs/work/2026-12-02-nilm-e0/results.json [--check]

Spec: docs/work/2026-12-02-nilm-e0/spec.md. Only DEV_HOMES can be opened; there is no home option.
"""

import argparse
import hashlib
import io
import itertools
import json
import pickle
import statistics
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

DEV_HOMES = (2, 6, 11, 15, 18)
COLUMNS = ("timestamp", "active_power", "reactive_power")
DAY = 86_400
MAX_LAG = 30
ON_W = 15  # plug ON threshold (Castangia)
MERGE_OFF_S, MIN_RUN_S, MIN_RUNS = 120, 30, 20
PAIR_WINDOW_S = 12 * 3600
SHIFT_S = ((3 * 24 + 7) * 60 + 13) * 60  # control: 3 d 7 h 13 min
# locked before the run (spec "Ngưỡng đăng ký trước"); never edit after seeing results
GATE_COVERAGE, GATE_PRECISION, GATE_RECALL = 0.60, 0.80, 0.50
GO_PAIRS, STOP_PAIRS, SPEC_PAIRS = 7, 4, 11
Q_GAIN, Q_LOSS = 0.05, 0.02
CLASSES = ("fridge", "kimchi-fridge", "rice-cooker", "washing-machine")
EXTRA = ("tv",)  # reported, outside N
CONFIGS = [  # same search budget for every arm
    {"dp_min": a, "settle": b, "tol": c}
    for a, b, c in itertools.product((15, 30, 60), (2, 5), (0.15, 0.30))
]
VALID_DAY = 0.95
ARMS = {  # arm -> (P key, Q key or None, sample spacing in s)
    "p_15s": ("p_15s", None, 15.0),
    "p_1hz": ("p", None, 1.0),
    "pq_1hz": ("p", "q", 1.0),
    "pq_15hz": ("p15", "q15", 1 / 15),
}


def open_home(root: Path, house: int, opener=None) -> zipfile.ZipFile:
    """Open one home's zip. opener(root, house) replaces the development-homes gate (L1 passes
    the signed-lock opener of scripts/nilm_limit.py); the default is unchanged."""
    if opener is not None:
        return opener(root, house)
    if house not in DEV_HOMES:
        raise PermissionError(f"home {house} is locked")
    return open_verified(root, house)


def open_verified(root: Path, house: int, manifest_path: Path | None = None) -> zipfile.ZipFile:
    """Open the zip of a home after the manifest check; the caller owns the permission gate.
    manifest_path defaults to root.parent/manifest.json; the locked path passes the hashed one."""
    path = root / f"enertalk-dataset-{house:02d}.zip"
    manifest = json.loads((manifest_path or root.parent / "manifest.json").read_text("utf-8"))
    entry = next((e for e in manifest if e["name"] == path.name), None)
    if entry is None:
        raise ValueError(f"{path.name}: not in the manifest")
    if not path.exists() or path.stat().st_size != entry["size"] or md5(path) != entry["md5"]:
        raise ValueError(f"{path.name}: incomplete or corrupt (md5/size differ from manifest)")
    home = zipfile.ZipFile(path)
    for name in home.namelist():
        if not name.startswith(f"{house:02d}/"):
            home.close()
            raise PermissionError(f"{path.name}: member {name} is outside home {house:02d}")
    return home


def md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as file:
        while chunk := file.read(1 << 24):
            digest.update(chunk)
    return digest.hexdigest()


def read_day(home: zipfile.ZipFile, member: str) -> pd.DataFrame:
    frame = pd.read_parquet(io.BytesIO(home.read(member)))
    missing = [c for c in COLUMNS if c not in frame.columns]
    if missing:
        raise ValueError(f"{member}: missing columns {missing}")
    return frame[list(COLUMNS)].sort_values("timestamp", ignore_index=True)


def _bin(frame: pd.DataFrame, origin_ms: float, rate: int) -> tuple[np.ndarray, ...]:
    """Mean P, Q and sample count per 1/rate s slot of the day; NaN samples poison the slot."""
    slot = np.floor((frame["timestamp"].to_numpy() - origin_ms) * rate / 1000).astype(np.int64)
    keep = (slot >= 0) & (slot < DAY * rate)
    slot, length = slot[keep], DAY * rate
    count = np.bincount(slot, minlength=length)
    with np.errstate(invalid="ignore", divide="ignore"):
        p, q = (
            np.bincount(slot, weights=frame[c].to_numpy()[keep], minlength=length) / count
            for c in ("active_power", "reactive_power")
        )
    return p, q, count


def bin_day(frames: dict[str, pd.DataFrame], origin_ms: float) -> dict:
    """frames: 'total' plus plug names. Plug order is the order of the dict."""
    p, q, n = _bin(frames["total"], origin_ms, 1)
    p15, q15, _ = _bin(frames["total"], origin_ms, 15)
    plugs = [_bin(f, origin_ms, 1) for name, f in frames.items() if name != "total"]
    return {
        "p": p,
        "q": q,
        "n": n,
        # jitter leaves some 1/15 s slots empty: carry the last sample at most one second
        "p15": pd.Series(p15).ffill(limit=15).to_numpy(np.float32),
        "q15": pd.Series(q15).ffill(limit=15).to_numpy(np.float32),
        "plug_p": np.column_stack([x[0] for x in plugs]),
        "plug_n": np.column_stack([x[2] for x in plugs]),
        "names": [name for name in frames if name != "total"],
    }


def finish_day(day: dict, scored: list[str], lag: int = 0) -> dict:
    """Shift plugs by the clock lag, mark valid seconds and mask every signal to them."""
    day = dict(day)
    if lag:
        for key, fill in (("plug_p", np.nan), ("plug_n", 0)):
            shifted = np.roll(day[key], lag, axis=0)
            if lag > 0:
                shifted[:lag] = fill
            else:
                shifted[lag:] = fill
            day[key] = shifted
    index = [day["names"].index(name) for name in scored]
    valid = (day["n"] >= 10) & np.isfinite(day["p"]) & np.isfinite(day["q"])
    valid &= (day["plug_n"][:, index] >= 1).all(axis=1)
    day["valid"] = valid
    p = np.where(valid, day["p"], np.nan)
    day["p_15s"] = p.reshape(-1, 15).mean(axis=1)
    mask15 = np.repeat(valid, 15)
    day["p15"] = np.where(mask15, day["p15"], np.nan)
    day["q15"] = np.where(mask15, day["q15"], np.nan)
    return day


def align_day(frames: dict[str, pd.DataFrame], origin_ms: float, scored: list[str]) -> dict:
    return finish_day(bin_day(frames, origin_ms), scored)


def clock_lag(total: np.ndarray, plugs: np.ndarray) -> int:
    """Lag k (s) maximising sum diff(total)[t] * diff(plugs)[t - k]; total[t] ~ plugs[t - k]."""
    a, b = (np.nan_to_num(np.diff(x)) for x in (total, plugs))
    n = len(a)
    score = [
        np.dot(a[k:], b[: n - k]) if k >= 0 else np.dot(a[: n + k], b[-k:])
        for k in range(-MAX_LAG, MAX_LAG + 1)
    ]
    return int(np.argmax(score)) - MAX_LAG


def median_lag(lags: list[int]) -> int:
    """Median lag in whole seconds, a .5 rounded away from zero; 0 when |lag| < 1."""
    m = statistics.median(lags) if lags else 0
    lag = int(np.sign(m) * np.floor(abs(m) + 0.5))
    return lag if abs(lag) >= 1 else 0


def gt_runs(p: np.ndarray) -> np.ndarray:
    """Plug runs as [start, end) s: ON >= 15 W, OFF gaps < 120 s merged, runs < 30 s dropped."""
    on = np.nan_to_num(p) >= ON_W
    step = np.diff(on.astype(np.int8), prepend=0, append=0)
    starts, ends = np.flatnonzero(step == 1), np.flatnonzero(step == -1)
    split = starts[1:] - ends[:-1] >= MERGE_OFF_S
    if not len(starts):
        return np.empty((0, 2), dtype=int)
    starts, ends = starts[np.r_[True, split]], ends[np.r_[split, True]]
    keep = ends - starts >= MIN_RUN_S
    return np.column_stack([starts[keep], ends[keep]])


def arm_signal(day: dict, arm: str) -> tuple[np.ndarray, float]:
    p, q, dt = ARMS[arm]
    return (day[p] if q is None else np.column_stack([day[p], day[q]])), dt


def smooth(signal: np.ndarray, dt: float, settle: float) -> np.ndarray:
    x = np.asarray(signal, dtype=np.float64).reshape(len(signal), -1)
    w = max(1, round(settle / dt))
    return pd.DataFrame(x).rolling(2 * (w // 2) + 1, center=True).median().to_numpy()


def detect(
    signal: np.ndarray,
    dt: float,
    dp_min: float,
    settle: float,
    tol: float,
    smoothed: np.ndarray | None = None,
) -> pd.DataFrame:
    """Hart-style runs on one day: median filter, step edges at local |dP| maxima, each up edge
    paired with the first unused down edge cancelling it within tol, inside 12 h. Overlaps allowed.
    """
    x = smooth(signal, dt, settle) if smoothed is None else smoothed
    w = max(1, round(settle / dt))
    delta = x[w:] - x[:-w]  # delta[t] = x[t + w] - x[t]
    size = np.nan_to_num(np.abs(delta[:, 0]))
    peak = pd.Series(size).rolling(2 * w + 1, center=True, min_periods=1).max().to_numpy()
    edge = np.flatnonzero((size >= dp_min) & (size == peak))
    sign = np.sign(delta[edge, 0])
    # a flat-topped peak gives up to w neighbours: keep the first of each same-sign cluster
    edge = edge[(np.diff(edge, prepend=-w - 1) > w) | (np.diff(sign, prepend=0) != 0)]
    time, vector = edge + w, delta[edge]
    up, down = vector[:, 0] > 0, vector[:, 0] < 0
    up_t, up_v, down_t, down_v = time[up], vector[up], time[down], vector[down]
    used = np.zeros(len(down_t), dtype=bool)
    rows = []
    for t, v in zip(up_t, up_v, strict=True):
        lo, hi = np.searchsorted(down_t, [t, t + PAIR_WINDOW_S / dt], side="right")
        ok = ~used[lo:hi] & (np.linalg.norm(down_v[lo:hi] + v, axis=1) <= tol * np.linalg.norm(v))
        if ok.any():
            j = lo + int(np.argmax(ok))
            used[j] = True
            rows.append((t * dt, down_t[j] * dt, v[0], v[1] if len(v) > 1 else 0.0))
    return pd.DataFrame(rows, columns=["start", "end", "dp", "dq"])


def _spans(runs: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    return np.floor(runs["start"].to_numpy()).astype(int), np.ceil(runs["end"].to_numpy()).astype(
        int
    )


def attribute(runs: pd.DataFrame, plug_p: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Plug index per run, -1 if none: >= 50 % of its valid seconds have the plug ON, the highest
    share wins, and |dP| is within [0.5, 2] x the plug's median ON power inside the run."""
    on = (np.nan_to_num(plug_p) >= ON_W) & valid[:, None]
    cum_on = np.vstack([np.zeros((1, on.shape[1])), np.cumsum(on, axis=0)])
    cum_valid = np.r_[0, np.cumsum(valid)]
    start, end = _spans(runs)
    seconds = cum_valid[end] - cum_valid[start]
    share = (cum_on[end] - cum_on[start]) / np.maximum(seconds, 1)[:, None]
    best = share.argmax(axis=1)
    labels = np.full(len(runs), -1)
    for i in np.flatnonzero((share.max(axis=1) >= 0.5) & (seconds > 0)):
        s, e, x = start[i], end[i], best[i]
        median = np.median(plug_p[s:e, x][on[s:e, x]])
        if 0.5 * median <= abs(runs["dp"].iat[i]) <= 2 * median:
            labels[i] = x
    return labels


def coverage(
    runs: pd.DataFrame, labels: np.ndarray, x: int, plug_p: np.ndarray, valid: np.ndarray
) -> float | None:
    """Share of the plug's ON energy inside the union of the runs attributed to it."""
    on = (np.nan_to_num(plug_p[:, x]) >= ON_W) & valid
    start, end = _spans(runs[labels == x])
    depth = np.zeros(len(on) + 1, dtype=int)
    np.add.at(depth, start, 1)
    np.add.at(depth, end, -1)
    inside = np.cumsum(depth[:-1]) > 0
    total = plug_p[on, x].sum()
    return float(plug_p[on & inside, x].sum() / total) if total > 0 else None


def link_precision(runs: pd.DataFrame, labels: np.ndarray, x: int, use_q: bool) -> float | None:
    """Precision of linking run pairs that touch plug x, at the smallest distance reaching
    recall 0.5 of the x-x pairs (2000 log bins)."""
    mine = np.flatnonzero(labels == x)
    if len(mine) < 2:
        return None
    columns = [np.log(np.abs(runs["dp"].to_numpy())) / 0.1]
    if use_q:
        columns.append(np.arcsinh(runs["dq"].to_numpy() / 50) / 0.1)
    columns.append(np.log((runs["end"] - runs["start"]).to_numpy()) / 0.5)
    features, other = np.column_stack(columns), labels != x
    pos, neg = np.zeros(2000), np.zeros(2000)

    def bins(d: np.ndarray) -> np.ndarray:
        index = np.floor((np.log10(np.maximum(d, 1e-12)) + 3) / 6 * 2000)
        return np.bincount(np.clip(index, 0, 1999).astype(int), minlength=2000)

    for i in mine:
        d = np.linalg.norm(features - features[i], axis=1)
        neg += bins(d[other])
        pos += bins(d[mine[mine > i]])
    cum_pos, cum_neg = np.cumsum(pos), np.cumsum(neg)
    k = int(np.argmax(cum_pos >= GATE_RECALL * cum_pos[-1]))
    return float(cum_pos[k] / (cum_pos[k] + cum_neg[k]))


def shift_control(plug_p: np.ndarray, valid: np.ndarray, shift: int = SHIFT_S) -> np.ndarray:
    """Rotate the plugs over the joined valid seconds, breaking their link to the total."""
    out = plug_p.copy()
    out[valid] = np.roll(plug_p[valid], shift, axis=0)
    return out


def decide(n_pass: int, n: int) -> dict:
    go, stop = -(-GO_PAIRS * n // SPEC_PAIRS), STOP_PAIRS * n // SPEC_PAIRS
    if n_pass >= go:
        action = "GO: write the method spec"
    elif n_pass <= stop:
        action = "STOP: drop the main direction, move to the 15 s P -> 15 Hz P+Q limit study"
    else:
        action = "E0b: fix the detector exactly once, same thresholds and control"
    return {"n_pairs": n, "n_pass": n_pass, "go_at": go, "stop_at": stop, "action": action}


def q_gate(pq: dict, p: dict) -> bool:
    gain = [pq[k] - p[k] for k in ("median_coverage", "median_precision")]
    return any(g >= Q_GAIN and other >= -Q_LOSS for g, other in (gain, gain[::-1]))


def list_days(home: zipfile.ZipFile, house: int) -> dict[str, dict[str, str]]:
    """{day: {device (lower case, 'total' included): member}} from the file names."""
    days: dict[str, dict[str, str]] = {}
    for name in home.namelist():
        parts = name.split("/")
        if len(parts) == 3 and parts[2].endswith(".parquet.gzip"):
            device = parts[2].split(".")[0].split("_", 1)[1].lower()
            days.setdefault(parts[1], {})[device] = name
    return days


def load_home(root: Path, house: int, opener=None) -> dict:
    """Bin every day of one home, find the clock lag and mark valid days."""
    with open_home(root, house, opener) as home:
        members = list_days(home, house)
        plugs = sorted({d for m in members.values() for d in m} - {"total"})
        scored = [d for d in CLASSES if d in plugs]
        info = {"columns": None, "inside_day_min": 1.0, "days_without_total": []}
        binned = []
        for day, files in sorted(members.items()):
            if "total" not in files:
                info["days_without_total"].append(day)
                continue
            frames = {"total": read_day(home, files["total"])}
            origin = pd.Timestamp(day, tz="UTC").timestamp() * 1000
            inside = frames["total"]["timestamp"].between(origin, origin + DAY * 1000).mean()
            info["inside_day_min"] = min(info["inside_day_min"], float(inside))
            info["columns"] = list(frames["total"].columns)
            for d in plugs:
                frames[d] = read_day(home, files[d]) if d in files else frames["total"].iloc[:0]
            binned.append((day, bin_day(frames, origin)))
    index = [plugs.index(d) for d in scored]
    lags = []
    for _, b in binned:
        day = finish_day(b, scored)
        if day["valid"].mean() >= VALID_DAY:
            plug_sum = np.nansum(day["plug_p"][:, index], axis=1)
            lags.append(clock_lag(np.where(day["valid"], day["p"], np.nan), plug_sum))
    lag = median_lag(lags)
    days = [finish_day(b, scored, lag) for _, b in binned]
    days = [d for d in days if d["valid"].mean() >= VALID_DAY]
    q_const = [bool(np.nanstd(d["q"][d["valid"]]) == 0) for d in days]
    gt = {
        d: sum(len(gt_runs(day["plug_p"][:, plugs.index(d)])) for day in days)
        for d in [*scored, *(e for e in EXTRA if e in plugs)]
    }
    return {
        "house": house,
        "plugs": plugs,
        "scored": scored,
        "days": days,
        "check": {
            **info,
            "n_days": len(binned),
            "valid_days": len(days),
            "lag_by_day": lags,
            "lag_median": lag,
            "q_present": bool(q_const) and not any(q_const),
            "q_constant_days": int(sum(q_const)),
            "pairs": gt,
        },
    }


def analyse_home(home: dict) -> dict:
    """All arms x 12 configs on one home. Keeps the runs so the control can re-score them."""
    days, plugs = home["days"], home["plugs"]
    p, valid = (
        np.concatenate([d["plug_p"] for d in days]),
        np.concatenate([d["valid"] for d in days]),
    )
    pairs = [*home["scored"], *(e for e in EXTRA if e in plugs)]
    out = {"plug_p": p, "valid": valid, "runs": {}, "scores": {}, "assigned_share": {}}
    for arm in ARMS:
        signals = [arm_signal(d, arm) for d in days]
        for settle in sorted({c["settle"] for c in CONFIGS}):
            smoothed = [smooth(x, dt, settle) for x, dt in signals]
            for ci, cfg in enumerate(CONFIGS):
                if cfg["settle"] != settle:
                    continue
                parts = []
                for k, ((x, dt), sm) in enumerate(zip(signals, smoothed, strict=True)):
                    r = detect(x, dt, cfg["dp_min"], settle, cfg["tol"], smoothed=sm)
                    parts.append(r.assign(start=r["start"] + k * DAY, end=r["end"] + k * DAY))
                runs = pd.concat(parts, ignore_index=True)
                out["runs"][arm, ci] = runs
                labels = attribute(runs, p, valid)
                out["assigned_share"][arm, ci] = float((labels >= 0).mean()) if len(runs) else 0.0
                out["scores"][arm, ci] = score_pairs(runs, labels, p, valid, home, pairs, arm)
    return out


def score_pairs(runs, labels, p, valid, home, pairs, arm) -> dict:
    out = {}
    for name in pairs:
        x = home["plugs"].index(name)
        cov = coverage(runs, labels, x, p, valid) if len(runs) else None
        prec = link_precision(runs, labels, x, arm.startswith("pq")) if len(runs) else None
        out[name] = {
            "gt_runs": home["check"]["pairs"][name],
            "assigned": int((labels == x).sum()),
            "coverage": cov,
            "precision": prec,
            "pass": passes(cov, prec, home["check"]["pairs"][name]),
        }
    return out


def passes(cov: float | None, prec: float | None, gt: int) -> bool:
    return (
        gt >= MIN_RUNS
        and cov is not None
        and prec is not None
        and cov >= GATE_COVERAGE
        and prec >= GATE_PRECISION
    )


def _median(values: list) -> float:
    return float(statistics.median(0.0 if v is None else v for v in values))


def _best(configs: list[dict], passes: str) -> int:
    """Arm config: most passes, then median coverage, then median precision."""
    return max(
        range(len(configs)),
        key=lambda i: tuple(configs[i][k] for k in (passes, "median_coverage", "median_precision")),
    )


def control_scores(arm: str, ci: int, homes: dict, analysed: dict) -> dict:
    """Shifted-plug control of one config, keyed '<home>/<plug>'."""
    control = {}
    for h, a in analysed.items():
        plug_c = shift_control(a["plug_p"], a["valid"])
        runs = a["runs"][arm, ci]
        labels = attribute(runs, plug_c, a["valid"]) if len(runs) else np.zeros(0, dtype=int)
        scored = score_pairs(runs, labels, plug_c, a["valid"], homes[h], homes[h]["scored"], arm)
        control.update({f"{h:02d}/{n}": e for n, e in scored.items()})
    return control


def q_alternatives(pq: list[dict], p: list[dict], selected: int, pq_valid, p_valid) -> dict:
    """Re-run the Q gate under other readings of config selection (verdict is unchanged).

    pq, p: per-config medians of the two arms; *_valid: passes per config after the control."""

    def pick(cfgs: list[dict], valid) -> int:
        return _best([{**c, "v": v} for c, v in zip(cfgs, valid, strict=True)], "v")

    i, j = pick(pq, pq_valid), pick(p, p_valid)
    return {
        "voided_excluded": {
            "pq": i,
            "p": j,
            "tie": len(set(pq_valid)) == 1 and len(set(p_valid)) == 1,
            "pass": q_gate(pq[i], p[j]),
        },
        "same_config": {
            "index": selected,
            "pass": q_gate(pq[selected], p[selected]),
            "n_shared_pass": sum(q_gate(a, b) for a, b in zip(pq, p, strict=True)),
        },
    }


def q_sensitivity(arms: dict, homes: dict, analysed: dict) -> dict:
    valid = {}
    for arm in ("pq_1hz", "p_1hz"):
        a = arms[arm]
        valid[arm] = [
            sum(
                e["pass"] and not control_scores(arm, ci, homes, analysed)[k]["pass"]
                for k, e in c["pairs"].items()
            )
            for ci, c in enumerate(a["configs"])
        ]
    pq, p = (arms[a]["configs"] for a in ("pq_1hz", "p_1hz"))
    return q_alternatives(pq, p, arms["pq_1hz"]["selected"], valid["pq_1hz"], valid["p_1hz"]) | {
        "passes_before_control": arms["pq_1hz"]["configs"][arms["pq_1hz"]["selected"]]["n_pass"]
    }


def require_q(data_check: dict) -> None:
    """Spec stop rule: no usable Q means no E0 verdict."""
    if not data_check["q_present"]:
        raise SystemExit("Q missing or constant on a valid day in some home: E0 stops (spec)")


def summarize_arm(arm: str, homes: dict, analysed: dict) -> dict:
    """Pick the one shared config for the arm, then run the shifted-plug control on it."""
    configs = []
    for ci, cfg in enumerate(CONFIGS):
        pairs = {
            f"{h:02d}/{name}": entry
            for h in analysed
            for name, entry in analysed[h]["scores"][arm, ci].items()
            if name in homes[h]["scored"]
        }
        entries = list(pairs.values())
        configs.append(
            {
                **cfg,
                "n_pass": sum(e["pass"] for e in entries),
                "median_coverage": _median([e["coverage"] for e in entries]),
                "median_precision": _median([e["precision"] for e in entries]),
                "assigned_share": {
                    f"{h:02d}": analysed[h]["assigned_share"][arm, ci] for h in analysed
                },
                "pairs": pairs,
                "tv": {
                    f"{h:02d}/tv": analysed[h]["scores"][arm, ci]["tv"]
                    for h in analysed
                    if "tv" in analysed[h]["scores"][arm, ci]
                },
            }
        )
    best = _best(configs, "n_pass")
    control = control_scores(arm, best, homes, analysed)
    chosen = configs[best]["pairs"]
    valid_pass = {k: e["pass"] and not control[k]["pass"] for k, e in chosen.items()}
    return {
        "configs": configs,
        "selected": best,
        "control": control,
        "valid_pass": valid_pass,
        "n_pass": sum(valid_pass.values()),
    }


def f(x: float | None) -> str:
    return "-" if x is None else f"{x:.2f}"


def _gains(pq: dict, p: dict) -> tuple[float, float]:
    return pq["median_coverage"] - p["median_coverage"], pq["median_precision"] - p[
        "median_precision"
    ]


def _verdict(pq: dict, p: dict) -> str:
    gc, gp = _gains(pq, p)
    how = "nhờ phủ" if gc >= Q_GAIN and gp >= -Q_LOSS else "nhờ precision"
    return (
        f"qua {how} (phủ {gc:+.4f}, precision {gp:+.4f})"
        if q_gate(pq, p)
        else (f"không qua (phủ {gc:+.4f}, precision {gp:+.4f})")
    )


def q_text(res: dict) -> list[str]:
    """Q gate in words, every number read from the results."""
    q, arms = res["q_gate"], res["arms"]
    pq, p = q["pq"], q["p"]
    gc, gp = _gains(pq, p)
    alt = q["sensitivity"]
    cfgs = {a: arms[a]["configs"] for a in ("pq_1hz", "p_1hz")}
    v, s = alt["voided_excluded"], alt["same_config"]
    cfg = lambda arm, i: (  # noqa: E731
        f"#{i} (dp_min {cfgs[arm][i]['dp_min']}, settle {cfgs[arm][i]['settle']}, "
        f"tol {cfgs[arm][i]['tol']})"
    )
    return [
        f"Phủ trung vị {pq['median_coverage']:.4f} so với {p['median_coverage']:.4f}; "
        f"precision trung vị {pq['median_precision']:.4f} so với {p['median_precision']:.4f}.",
        "",
        f"- Biên: precision {gp:+.4f} so với ngưỡng +{Q_GAIN} (dư {gp - Q_GAIN:+.4f}); "
        f"phủ {gc:+.4f} so với giới hạn mất -{Q_LOSS} (còn {gc + Q_LOSS:+.4f}).",
        f"- Trung vị precision pq_1hz {pq['median_precision']:.4f} so với cổng cặp "
        f"{GATE_PRECISION} (thấp hơn {GATE_PRECISION / pq['median_precision']:.0f} lần); "
        f"p_1hz {p['median_precision']:.4f} (thấp hơn {GATE_PRECISION / p['median_precision']:.0f} "
        "lần). Hai nhánh đều xa cổng cặp.",
        f"- Kết quả phụ thuộc cách chọn cấu hình. Chọn cấu hình đếm số cặp qua trước đối chứng "
        f"dịch: pq_1hz đếm {alt['passes_before_control']} cặp qua, rồi đối chứng hủy "
        "cặp đó.",
        f"- Loại cặp bị hủy khỏi phép chọn: {'mọi cấu hình hòa' if v['tie'] else 'không hòa'}; "
        f"chọn pq_1hz {cfg('pq_1hz', v['pq'])}, p_1hz {cfg('p_1hz', v['p'])}; cổng Q "
        f"{_verdict(cfgs['pq_1hz'][v['pq']], cfgs['p_1hz'][v['p']])}.",
        f"- Cùng cấu hình {cfg('pq_1hz', s['index'])} ở cả hai nhánh: cổng Q "
        f"{_verdict(cfgs['pq_1hz'][s['index']], cfgs['p_1hz'][s['index']])}; "
        f"{s['n_shared_pass']}/{len(CONFIGS)} cấu hình dùng chung qua cổng.",
        "",
        "Kết luận: cổng Q "
        + ("qua về mặt kỹ thuật, không phải bằng chứng Q giúp ích." if q["pass"] else "không qua."),
    ]


def write_report(path: Path, res: dict) -> None:
    n = res["decision"]["n_pairs"]
    arms = res["arms"]
    lines = [
        "# E0: trần dò và trần nối lượt chạy trên ENERTALK",
        "",
        f"**{res['decision']['action']}** ({res['decision']['n_pass']}/{n} cặp qua cổng, "
        f"GO từ {res['decision']['go_at']}, dừng ở {res['decision']['stop_at']}). "
        "Cổng Q: "
        + (
            "qua về mặt kỹ thuật, không phải bằng chứng Q giúp ích."
            if res["q_gate"]["pass"]
            else "không qua, bỏ tuyên bố Q."
        ),
        "",
        "Cấu hình chọn trên chính dữ liệu chấm nên đây là trần lạc quan.",
        "Không tuyên bố về chuyển hộ, Việt Nam, điều hòa hay ý nghĩa thống kê.",
        "",
        "## Bốn nhánh",
        "",
        "| Nhánh | dp_min | settle | tol | Cặp qua (sau đối chứng) "
        "| Phủ trung vị | Precision trung vị |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for arm, a in arms.items():
        c = a["configs"][a["selected"]]
        lines.append(
            f"| {arm} | {c['dp_min']} | {c['settle']} | {c['tol']} | {a['n_pass']}/{n} | "
            f"{f(c['median_coverage'])} | {f(c['median_precision'])} |"
        )
    a = arms["pq_1hz"]
    chosen = a["configs"][a["selected"]]
    lines += [
        "",
        "## pq_1hz theo cặp",
        "",
        "| Cặp | Lượt thật | Lượt gán | Phủ kWh | Precision | Đối chứng qua | Đạt |",
        "|---|---:|---:|---:|---:|---|---|",
    ]
    for k, e in chosen["pairs"].items():
        ctl = a["control"][k]["pass"]
        lines.append(
            f"| {k} | {e['gt_runs']} | {e['assigned']} | {f(e['coverage'])} | "
            f"{f(e['precision'])} | {'có' if ctl else 'không'} | "
            f"{'có' if a['valid_pass'][k] else 'không'} |"
        )
    lines += [
        "",
        "## Báo thêm",
        "",
        "Precision bộ dò: tỷ lệ lượt gán được cho một ổ nào đó (cận dưới), theo hộ.",
        "",
        "| Hộ | " + " | ".join(arms) + " |",
        "|---|" + "---:|" * len(arms),
    ]
    for h in chosen["assigned_share"]:
        shares = (a["configs"][a["selected"]]["assigned_share"][h] for a in arms.values())
        lines.append(f"| {h} | " + " | ".join(f(s) for s in shares) + " |")
    lines += [
        "",
        "Cặp TV (ngoài N, pq_1hz):",
        "",
        "| Cặp | Lượt thật | Lượt gán | Phủ kWh | Precision |",
        "|---|---:|---:|---:|---:|",
    ]
    for k, e in chosen["tv"].items():
        lines.append(
            f"| {k} | {e['gt_runs']} | {e['assigned']} | {f(e['coverage'])} | {f(e['precision'])} |"
        )
    lines += ["", "## Cổng Q (pq_1hz so với p_1hz)", "", *q_text(res), ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def check_summary(homes: dict, missing: dict) -> dict:
    scored = sum(len(h["scored"]) for h in homes.values())
    return {
        "homes": {f"{h:02d}": v["check"] for h, v in homes.items()},
        "missing": {f"{h:02d}": why for h, why in missing.items()},
        "n_pairs": scored,
        "pairs_expected": SPEC_PAIRS,
        "q_present": all(v["check"]["q_present"] for v in homes.values()),
    }


def _plain(value):
    if hasattr(value, "item"):  # numpy scalar
        return value.item()
    raise TypeError(f"not JSON serialisable: {type(value)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--from-cache", action="store_true", help="skip the zips, reuse e0_cache/analysed.pkl"
    )
    args = parser.parse_args()
    homes, missing, analysed = {}, {}, {}
    cache = args.root.parent / "e0_cache"
    if args.from_cache:  # a pickle written by this script: trusted local file
        homes, missing, analysed = pickle.loads((cache / "analysed.pkl").read_bytes())
    else:
        for house in DEV_HOMES:
            try:
                homes[house] = load_home(args.root, house)
            except ValueError as error:  # incomplete zip: skip and report
                missing[house] = str(error)
                continue
            if not args.check:
                analysed[house] = analyse_home(homes[house])
                homes[house]["days"] = []  # free the 15 Hz arrays
    if analysed and not args.from_cache:  # a 1 h run: keep it so a report bug costs nothing
        cache.mkdir(exist_ok=True)
        (cache / "analysed.pkl").write_bytes(pickle.dumps((homes, missing, analysed)))
    out = {"data_check": check_summary(homes, missing)}
    if not args.check:
        if missing:
            raise SystemExit(f"homes missing, no full run: {missing}")
        require_q(out["data_check"])
        arms = {arm: summarize_arm(arm, homes, analysed) for arm in ARMS}
        pq, p = (arms[a]["configs"][arms[a]["selected"]] for a in ("pq_1hz", "p_1hz"))
        out |= {
            "thresholds": {
                "coverage": GATE_COVERAGE,
                "precision": GATE_PRECISION,
                "recall": GATE_RECALL,
                "go_pairs": GO_PAIRS,
                "stop_pairs": STOP_PAIRS,
                "q_gain": Q_GAIN,
                "q_loss": Q_LOSS,
            },
            "arms": arms,
            "decision": decide(arms["pq_1hz"]["n_pass"], out["data_check"]["n_pairs"]),
            "q_gate": {
                "pq": pq,
                "p": p,
                "pass": q_gate(pq, p),
                "sensitivity": q_sensitivity(arms, homes, analysed),
            },
        }
        slim = ("pairs", "tv", "assigned_share")
        out["q_gate"] |= {
            k: {key: v for key, v in out["q_gate"][k].items() if key not in slim}
            for k in ("pq", "p")
        }
    args.output.write_text(
        json.dumps(out, indent=2, allow_nan=False, default=_plain) + "\n", encoding="utf-8"
    )
    if not args.check:
        write_report(args.output.with_name("report.md"), out)
    print(json.dumps(out["data_check"], indent=2))


if __name__ == "__main__":
    main()
