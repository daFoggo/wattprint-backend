"""ID-limit: what the total signal lets a detector see and tell apart, on the development homes.

    uv run --with pyarrow python -m scripts.nilm_limit dataset/external/enertalk/zips \
        docs/work/2026-12-02-nilm-limit --split dev --stage events|detect|ident|report|lock-draft
    ... --split locked --check          # L2: valid days, true events, eligible pairs; no metric
    ... --split locked --stage events|detect|ident|report    # L3

Spec: docs/work/2026-12-02-nilm-limit/spec.md. --split dev opens DEV_HOMES only. --split locked
refuses to run unless out/lock.json is signed by the user (signed, signer, date) and the sha256 of
spec.md, this file, nilm_e0.py and manifest.json match it; the homes, the detector config of each
arm and the 15 Hz normalisation then come from lock.json, never from the data.
"""

import argparse
import hashlib
import json
import math
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import rankdata

from scripts import nilm_e0 as e0

DEV_HOMES = (2, 6, 11, 15, 18)
# the 15 locked homes; lock.json may list a subset, never 00 and 05 (used) or a development home
LOCKED_ALLOWED = (1, 3, 4, 7, 8, 9, 10, 12, 13, 14, 16, 17, 19, 20, 21)
REPO = Path(__file__).resolve().parents[3]
MANIFEST = "dataset/external/enertalk/manifest.json"
LOCK_FILES = (  # every file the locked run reads for code, rules or constants
    "docs/work/2026-12-02-nilm-limit/spec.md",
    "services/core/scripts/nilm_limit.py",
    "services/core/scripts/nilm_e0.py",
    MANIFEST,
)
DAY = e0.DAY
CLASS_LIST = (
    "fridge",
    "kimchi-fridge",
    "rice-cooker",
    "washing-machine",
    "tv",
    "microwave",
    "water-purifier",
)
ARMS = e0.ARMS
# design constants: free before lock.json, logged in design-log.md
THETA_FLOOR, THETA_FRAC = 15.0, 0.2  # theta_X = max(15 W, 0.2 x p95 ON power of X)
TRUTH_SETTLE = 3  # s, median filter of the plug edge finder
EDGE_FLOOR = 10.0  # lowest dp_min stored for detector edges
SETTLES, DP_MINS = (1, 2, 5), (10, 15, 30, 60)
TAU = {"p_15s": 15.0, "p_1hz": 2.0, "pq_1hz": 2.0, "pq_15hz": 2.0}
TAU_SENSITIVITY = 15.0
MATCH_REL, MATCH_ABS = 0.3, 10.0
ISO_S, ISO_OWN_S, REF_W = 10.0, 2.0, 15.0
SNR_BINS = (3.0, 10.0)
KNN_K, FPR = 5, 0.01
HARD_LOW, HARD_HIGH = 0.67, 1.5
NS = (5, 10, 20, 40, 80)
MIN_UPS, MIN_DAYS, MIN_DAYS_M4, MIN_TEST_POS = 20, 7, 14, 10
SEGMENT_TOL_S = 3.0
DROPOUT_S, DROPOUT_TOL = 5, 0.2  # plug meter faults: NaN or OFF gaps <= 5 s inside one level
BRIDGE_S = 30  # ON segments do not end in a data hole of <= 30 s between two ON samples
HOLE_S, SLOT_MIN_VALID = 4, 8  # truth events need a valid total within +-4 s; 15 s slot >= 8 s
SHIFT_S = e0.SHIFT_S
BOOT_N, BOOT_SEED = 10_000, 0
OVERSHOOT_CAP = 5.0  # ratio; a tiny step makes the ratio explode and the pooled std meaningless
FEATURE_WINDOW = (-45, 106)  # 15 Hz samples around an edge: -3 s .. +7 s
_ZERO15 = np.broadcast_to(np.float32(0), (DAY * 15,))


class LockError(Exception):
    """lock.json is missing, unsigned or does not match the files it was signed for."""


def open_dev(root: Path, house: int):
    if house not in DEV_HOMES:
        raise PermissionError(f"home {house} is not a development home")
    return e0.open_home(root, house)


def locked_opener(lock: dict):
    """Opener of a signed lock: only the homes it lists, and only those among the 15."""
    homes = tuple(lock["locked_homes"])

    def opener(root: Path, house: int):
        if house not in LOCKED_ALLOWED or house not in homes:
            raise PermissionError(f"home {house} is not in the signed lock")
        # the manifest that lock.json hashes, never one found next to the caller's root
        return e0.open_verified(root, house, REPO / MANIFEST)

    return opener


def settles(arm: str) -> tuple[int, ...]:
    return (2,) if arm == "p_15s" else SETTLES  # 15 s slots: the median filter is one sample


def edges(signal: np.ndarray, dt: float, dp_min: float, settle: float) -> pd.DataFrame:
    """E0 edge finder, before the up/down pairing: median filter, |dP| local maxima, first of each
    flat-topped cluster. t is in s from the start of the signal, i in samples."""
    x = e0.smooth(signal, dt, settle)
    w = max(1, round(settle / dt))
    delta = x[w:] - x[:-w]
    size = np.nan_to_num(np.abs(delta[:, 0]))
    peak = pd.Series(size).rolling(2 * w + 1, center=True, min_periods=1).max().to_numpy()
    edge = np.flatnonzero((size >= dp_min) & (size == peak))
    sign = np.sign(delta[edge, 0])
    edge = edge[(np.diff(edge, prepend=-w - 1) > w) | (np.diff(sign, prepend=0) != 0)]
    vector = delta[edge]
    return pd.DataFrame(
        {
            "i": edge + w,
            "t": (edge + w) * dt,
            "dp": vector[:, 0],
            "dq": vector[:, 1] if vector.shape[1] > 1 else np.zeros(len(edge)),
        }
    )


def theta_x(p: np.ndarray) -> float:
    on = p[np.isfinite(p) & (p >= e0.ON_W)]
    return max(THETA_FLOOR, THETA_FRAC * float(np.percentile(on, 95))) if len(on) else THETA_FLOOR


def match(
    t_true: np.ndarray, dp_true: np.ndarray, t_det: np.ndarray, dp_det: np.ndarray, tau: float
) -> np.ndarray:
    """Detector edge per true event (-1: none). Same sign, |dt| <= tau, |ddP| <= 0.3|dP| + 10 W,
    greedy one-to-one by time distance. t_det must be sorted."""
    out = np.full(len(t_true), -1)
    if not len(t_true) or not len(t_det):
        return out
    lo = np.searchsorted(t_det, t_true - tau, "left")
    n = np.searchsorted(t_det, t_true + tau, "right") - lo
    ti = np.repeat(np.arange(len(t_true)), n)
    di = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + np.repeat(lo, n)
    ok = np.sign(dp_det[di]) == np.sign(dp_true[ti])
    ok &= np.abs(dp_det[di] - dp_true[ti]) <= MATCH_REL * np.abs(dp_true[ti]) + MATCH_ABS
    ti, di = ti[ok], di[ok]
    order = np.argsort(np.abs(t_det[di] - t_true[ti]), kind="stable")
    used_true, used_det = np.zeros(len(t_true), bool), np.zeros(len(t_det), bool)
    for a, b in zip(ti[order], di[order], strict=True):
        if not used_true[a] and not used_det[b]:
            out[a] = b
            used_true[a] = used_det[b] = True
    return out


def shift_times(t: np.ndarray, valid: np.ndarray, shift: int) -> np.ndarray:
    """Control: rotate event times over the joined valid seconds (as E0 does for the plugs)."""
    index = np.flatnonzero(valid)
    whole = np.floor(t).astype(int)
    rank = np.minimum(np.searchsorted(index, whole), len(index) - 1)
    return index[(rank + shift) % len(index)] + (t - whole)


def match_index(
    truth: pd.DataFrame,
    det: pd.DataFrame,
    tau: float,
    valid: np.ndarray | None = None,
    shift: int = 0,
) -> np.ndarray:
    """Detector edge per true event (-1: none); with shift, the control (events rotated)."""
    t = truth["t"].to_numpy()
    if shift:
        t = shift_times(t, valid, shift)
    return match(t, truth["dp"].to_numpy(), det["t"].to_numpy(), det["dp"].to_numpy(), tau)


def match_flags(truth, det, tau, valid=None, shift=0) -> np.ndarray:
    return match_index(truth, det, tau, valid, shift) >= 0


def _count(sorted_t: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    return np.searchsorted(sorted_t, hi, "right") - np.searchsorted(sorted_t, lo, "left")


def isolated(
    t: np.ndarray, sign: np.ndarray, ref_t: np.ndarray, ref_sign: np.ndarray
) -> np.ndarray:
    """No total edge other than the event's own within +-10 s."""
    near = _count(ref_t, t - ISO_S, t + ISO_S)
    up, down = ref_t[ref_sign > 0], ref_t[ref_sign < 0]
    own = np.where(
        sign > 0,
        _count(up, t - ISO_OWN_S, t + ISO_OWN_S),
        _count(down, t - ISO_OWN_S, t + ISO_OWN_S),
    )
    return near - np.minimum(own, 1) == 0


def step_snr(dp: np.ndarray, t: np.ndarray, p: np.ndarray) -> np.ndarray:
    """|dP| over the std of the 1 Hz total's differences, 60 s ending 6 s before the step."""
    sd = pd.Series(np.diff(p)).rolling(60, min_periods=30).std(ddof=0).to_numpy()
    k = np.floor(t).astype(int) - 6
    out = np.full(len(t), np.nan)
    ok = (k >= 0) & (k < len(sd))
    with np.errstate(divide="ignore"):
        out[ok] = np.abs(dp[ok]) / sd[k[ok]]
    return out


def transient_features(p15: np.ndarray, i: np.ndarray) -> np.ndarray:
    """[overshoot, settling time (s, <= 5)] of the 15 Hz P around each edge at sample i.
    Level before = median of -3..-1 s, after = median of +5..+7 s. Overshoot = excess of the
    first second over the step, as a ratio; settling = last time outside a 10 % band."""
    lo, hi = FEATURE_WINDOW
    index = i[:, None] + np.arange(lo, hi)
    outside = (index < 0) | (index >= len(p15))
    w = np.where(
        outside, np.nan, np.asarray(p15, dtype=np.float64)[np.clip(index, 0, len(p15) - 1)]
    )
    before, after = np.median(w[:, :30], axis=1), np.median(w[:, 120:150], axis=1)
    step = after - before
    size = np.abs(step)
    with np.errstate(invalid="ignore", divide="ignore"):
        first = (np.sign(step)[:, None] * (w[:, 45:60] - before[:, None])).max(axis=1)
        overshoot = np.where(size > 0, np.clip(first / size - 1, 0.0, OVERSHOOT_CAP), np.nan)
        out = np.abs(w[:, 45:120] - after[:, None]) > 0.1 * size[:, None]
    last = out.shape[1] - np.argmax(out[:, ::-1], axis=1)
    settle = np.where(out.any(axis=1), last, 0) / 15
    return np.column_stack([overshoot, np.where(np.isnan(overshoot), np.nan, settle)])


def features(
    dp: np.ndarray,
    dq: np.ndarray,
    arm: str,
    trans: np.ndarray | None = None,
    scale: np.ndarray | None = None,
) -> np.ndarray:
    """Spec M3 features: log|dP|/0.1; pq arms add asinh(dQ/50)/0.1; pq_15hz adds the two
    transient features divided by their pooled std."""
    cols = [np.log(np.abs(dp)) / 0.1]
    if arm.startswith("pq"):
        cols.append(np.arcsinh(dq / 50) / 0.1)
    out = np.column_stack(cols)
    return np.column_stack([out, trans / scale]) if arm == "pq_15hz" else out


def knn_scores(train_x: np.ndarray, train_y: np.ndarray, test_x: np.ndarray, k: int = KNN_K):
    """s = d_other / (d_X + d_other); d = mean distance to the k nearest training events."""
    ours, others = train_x[train_y], train_x[~train_y]
    if not len(ours) or not len(others) or not len(test_x):
        return np.full(len(test_x), np.nan)

    def dist(cls: np.ndarray) -> np.ndarray:
        d = cKDTree(cls).query(test_x, k=min(k, len(cls)))[0]
        return d.reshape(len(test_x), -1).mean(axis=1)

    d_x, d_o = dist(ours), dist(others)
    total = d_x + d_o
    return np.where(total > 0, d_o / np.where(total > 0, total, 1), 0.5)


def lodo_scores(x: np.ndarray, y: np.ndarray, day: np.ndarray, k: int = KNN_K) -> np.ndarray:
    """Leave-one-day-out scores inside one home."""
    out = np.full(len(x), np.nan)
    for d in np.unique(day):
        test = day == d
        out[test] = knn_scores(x[~test], y[~test], x[test], k)
    return out


def _auc_tpr(pos: np.ndarray, neg: np.ndarray) -> tuple[float | None, float | None]:
    if not len(pos) or not len(neg):
        return None, None
    ranks = rankdata(np.r_[pos, neg])
    auc = (ranks[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))
    return float(auc), float(np.mean(pos > np.quantile(neg, 1 - FPR, method="higher")))


def ability(score: np.ndarray, y: np.ndarray, hard: np.ndarray) -> dict:
    """AUC and TPR at FPR 1 % against (all) every other event and (hard) the size-matched ones."""
    ok = np.isfinite(score)
    pos = score[ok & y]
    out = {"n_pos": int(len(pos)), "n_neg": int((ok & ~y).sum())}
    out["n_hard"] = int((ok & ~y & hard).sum())
    for name, neg in (("all", ok & ~y), ("hard", ok & ~y & hard)):
        out["auc_" + name], out["tpr_" + name] = _auc_tpr(pos, score[neg])
    return out


def tpr_curve(
    x: np.ndarray, y: np.ndarray, day: np.ndarray, t: np.ndarray, hard: np.ndarray, grid=NS
) -> dict:
    """M4: TPR (hard negatives) when training on the first n events of X and the days they cover,
    tested on the later days. None when fewer than n events exist or too few remain to test."""
    pos_t = np.sort(t[y])
    out = {}
    for n in grid:
        out[n] = None
        if len(pos_t) < n:
            continue
        cut = pos_t[n - 1]
        last = int(cut // DAY)
        train = (day < last) | ((day == last) & (t <= cut) & y) | ((day == last) & ~y)
        test = day > last
        if (test & y).sum() < MIN_TEST_POS:
            continue
        score = knn_scores(x[train], y[train], x[test])
        out[n] = ability(score, y[test], hard[test])["tpr_hard"]
    return out


def n90(curve: dict) -> int | None:
    """Smallest n reaching 90 % of the value at n = 80 (NS[-1]). None, not evaluable, when n = 80
    could not be run: the largest feasible n is then only descriptive (m4 "n_max")."""
    ref = curve.get(NS[-1])
    if ref is None:
        return None
    return min(n for n, v in curve.items() if v is not None and v >= 0.9 * ref)


def on_segments(p: np.ndarray, theta: float) -> tuple[np.ndarray, np.ndarray]:
    """ON stretches (P >= theta, gaps not merged) as [start, end) s; a day boundary ends one."""
    on = np.pad(np.nan_to_num(p, nan=0.0).reshape(-1, DAY) >= theta, ((0, 0), (1, 1)))
    step = np.diff(on.astype(np.int8), axis=1)
    (r1, c1), (r2, c2) = np.nonzero(step == 1), np.nonzero(step == -1)
    return r1 * DAY + c1, r2 * DAY + c2


def _nearest(times: np.ndarray, target: np.ndarray, tol: float) -> np.ndarray:
    if not len(times):
        return np.full(len(target), -1)
    k = np.searchsorted(times, target)
    left, right = np.clip(k - 1, 0, len(times) - 1), np.clip(k, 0, len(times) - 1)
    best = np.where(np.abs(times[left] - target) <= np.abs(times[right] - target), left, right)
    return np.where(np.abs(times[best] - target) <= tol, best, -1)


def segment_events(start, end, t: np.ndarray, direction: np.ndarray, tol=SEGMENT_TOL_S):
    """Index (into the true events) of the up edge opening and the down edge closing a segment."""
    ups, downs = np.flatnonzero(direction > 0), np.flatnonzero(direction < 0)
    out = []
    for subset, target in ((ups, start), (downs, end)):
        found = _nearest(t[subset], np.asarray(target, dtype=float), tol)
        out.append(np.where(found >= 0, subset[np.maximum(found, 0)], -1))
    return out[0], out[1]


def boot_ci(per_home: dict, n: int = BOOT_N, seed: int = BOOT_SEED) -> dict:
    """Median of the pooled pairs and its 95 % percentile CI, resampling homes with replacement."""
    arrays = [np.asarray(v, dtype=float) for v in per_home.values()]
    arrays = [a[np.isfinite(a)] for a in arrays]
    rng = np.random.default_rng(seed)
    draws = np.full(n, np.nan)
    for b in range(n):
        pooled = np.concatenate([arrays[i] for i in rng.integers(0, len(arrays), len(arrays))])
        if len(pooled):
            draws[b] = np.median(pooled)
    lo, hi = np.nanpercentile(draws, [2.5, 97.5])
    below, above = np.nanmean(draws <= 0), np.nanmean(draws >= 0)
    point = np.median(np.concatenate(arrays)) if any(len(a) for a in arrays) else np.nan
    return {
        "median": float(point),
        "lo": float(lo),
        "hi": float(hi),
        "p": float(min(1.0, 2 * min(below, above))),  # two-sided bootstrap p against 0
    }


def fill_holes(x: np.ndarray, max_gap: int = DROPOUT_S, floor: float = -np.inf) -> np.ndarray:
    """Linear fill of NaN runs of at most max_gap s with a sample >= floor on both sides."""
    x = np.array(x, dtype=np.float64)
    nan = np.isnan(x)
    step = np.diff(np.r_[False, nan, False].astype(np.int8))
    start, end = np.flatnonzero(step == 1), np.flatnonzero(step == -1)
    keep = (end - start <= max_gap) & (start > 0) & (end < len(x))
    for s, e in zip(start[keep], end[keep], strict=True):
        if x[s - 1] >= floor and x[e] >= floor:
            x[s:e] = np.linspace(x[s - 1], x[e], e - s + 2)[1:-1]
    return x


def repair_dropouts(p: np.ndarray, max_gap: int = DROPOUT_S, tol: float = DROPOUT_TOL):
    """Plug meter faults the total never shows: fill NaN holes and OFF gaps of at most max_gap s
    that sit between two ON samples of the same level (within tol). Returns (p, OFF gaps filled)."""
    x = fill_holes(p, max_gap)
    off = np.nan_to_num(x, nan=np.inf) < e0.ON_W  # NaN is missing, not OFF
    step = np.diff(np.r_[False, off, False].astype(np.int8))
    start, end = np.flatnonzero(step == 1), np.flatnonzero(step == -1)
    keep = (end - start <= max_gap) & (start > 0) & (end < len(x))
    start, end = start[keep], end[keep]
    pre, post = x[start - 1], x[end]
    ok = np.isfinite(pre) & np.isfinite(post) & (pre >= e0.ON_W) & (post >= e0.ON_W)
    ok &= np.abs(pre - post) <= tol * np.maximum(pre, post)
    for s, e, a, b in zip(start[ok], end[ok], pre[ok], post[ok], strict=True):
        x[s:e] = np.linspace(a, b, e - s + 2)[1:-1]
    return x, int(ok.sum())


def day_edges(signal: np.ndarray, dt: float, dp_min: float, settle: float, n_days: int):
    """edges() day by day over a concatenation of n_days days; t counts from the first day."""
    step = round(DAY / dt)
    parts = []
    for k in range(n_days):
        e = edges(signal[k * step : (k + 1) * step], dt, dp_min, settle)
        parts.append(e.assign(t=e["t"] + k * DAY, day=k))
    return pd.concat(parts, ignore_index=True)


def slot_mean(p: np.ndarray) -> np.ndarray:
    """15 s meter reading: mean of the valid seconds of each slot, NaN under SLOT_MIN_VALID."""
    slots = p.reshape(-1, 15)
    count = np.isfinite(slots).sum(axis=1)
    total = np.where(np.isfinite(slots), slots, 0.0).sum(axis=1)
    return np.where(count >= SLOT_MIN_VALID, total / np.maximum(count, 1), np.nan)


def near_valid(t: np.ndarray, valid: np.ndarray, half: int = HOLE_S) -> np.ndarray:
    """True when every second within +-half s of t is valid on the total."""
    whole = np.floor(t).astype(int)
    lo, hi = np.clip(whole - half, 0, len(valid)), np.clip(whole + half + 1, 0, len(valid))
    bad = np.r_[0, np.cumsum(~valid)]
    return bad[hi] - bad[lo] == 0


def one_hz_layer(c: dict) -> dict:
    """Detector edges of the 1 Hz and 15 s arms, true events and ON segments of every plug.
    c: p, q (total, NaN on invalid seconds), valid, plug_p (N x plugs, NaN on invalid), plugs."""
    n_days = len(c["p"]) // DAY
    p, q = np.asarray(c["p"], dtype=np.float64), np.asarray(c["q"], dtype=np.float64)
    c["edges"] = {
        ("pq_1hz", s): day_edges(np.column_stack([p, q]), 1.0, EDGE_FLOOR, s, n_days)
        for s in SETTLES
    }
    c["edges"]["p_15s", 2] = day_edges(slot_mean(p), 15.0, EDGE_FLOOR, 2, n_days)
    ref = day_edges(p, 1.0, REF_W, TRUTH_SETTLE, n_days)
    c["truth"], c["theta"], c["segments"], c["check"] = {}, {}, {}, {}
    c["undefined"], c["undefined_events"] = {}, 0
    for j, name in enumerate(c["plugs"]):
        if name not in CLASS_LIST:
            continue
        x, repaired = repair_dropouts(c["plug_p"][:, j])
        theta = c["theta"][name] = theta_x(x)
        e = day_edges(x, 1.0, theta, TRUTH_SETTLE, n_days)[["t", "dp", "day"]]
        sign = np.sign(e["dp"].to_numpy())
        defined = near_valid(e["t"].to_numpy(), np.isfinite(p))
        e = e.assign(
            iso=isolated(
                e["t"].to_numpy(), sign, ref["t"].to_numpy(), np.sign(ref["dp"].to_numpy())
            ),
            snr=step_snr(e["dp"].to_numpy(), e["t"].to_numpy(), p),
        )
        bridged = fill_holes(x, BRIDGE_S, floor=theta)
        start, end = on_segments(bridged, theta)
        total = np.r_[0.0, np.cumsum(np.nan_to_num(bridged))]
        iu, idn = segment_events(start, end, e["t"].to_numpy(), sign)
        # events beside a hole in the total are undefined: out of recall, and segments leaning on
        # them are out of M5. Segment indices point into the table of defined events.
        newindex = np.where(defined, np.cumsum(defined) - 1, -1)
        lost = ((iu >= 0) & ~defined[np.maximum(iu, 0)]) | (
            (idn >= 0) & ~defined[np.maximum(idn, 0)]
        )
        c["segments"][name] = pd.DataFrame(
            {
                "start": start,
                "end": end,
                "kwh": (total[end] - total[start]) / 3.6e6,
                "iu": np.where(iu >= 0, newindex[np.maximum(iu, 0)], -1),
                "id": np.where(idn >= 0, newindex[np.maximum(idn, 0)], -1),
                "assess": ~lost,
            }
        )
        c["truth"][name] = e[defined].reset_index(drop=True)
        # kept apart: their detector edges are X's own and leave the M3 negatives (see ident_home)
        c["undefined"][name] = e[~defined].reset_index(drop=True)
        c["undefined_events"] += int((~defined).sum())
        sign = sign[defined]
        ups, downs = int((sign > 0).sum()), int((sign < 0).sum())
        on = x[np.isfinite(x) & (x >= e0.ON_W)]
        c["check"][name] = {
            "theta_w": theta,
            "dropouts_repaired": repaired,
            "up": ups,
            "down": downs,
            "balance": abs(ups - downs) / max(ups, 1),
            "balanced": abs(ups - downs) <= 0.1 * ups,
            "ups_per_day": ups / max(n_days, 1),
            "duty": float(len(on) / max(int(c["valid"].sum()), 1)),
            "on_median_w": float(np.median(on)) if len(on) else None,
            "segments": int(len(start)),
            "segment_kwh": float(c["segments"][name]["kwh"].sum()),
        }
    return c


def fifteen_hz_day(p15: np.ndarray, q15: np.ndarray, day: int) -> dict:
    """Detector edges of one day of the 15 Hz arm, with their transient features."""
    out = {}
    signal = np.column_stack([p15, q15])
    for s in SETTLES:
        e = edges(signal, 1 / 15, EDGE_FLOOR, s)
        trans = transient_features(p15, e["i"].to_numpy())
        out[s] = e.assign(
            t=e["t"] + day * DAY, day=day, overshoot=trans[:, 0], settle_s=trans[:, 1]
        ).drop(columns="i")
    return out


def bin_home(root: Path, house: int, opener=open_dev) -> dict:
    """Pass 1: valid 1 Hz seconds, clock lag, plugs. 15 Hz data are not kept."""
    with opener(root, house) as home:
        members = e0.list_days(home, house)
        plugs = sorted({d for m in members.values() for d in m} - {"total"})
        scored = [d for d in e0.CLASSES if d in plugs]
        binned = []
        for date, files in sorted(members.items()):
            if "total" not in files:
                continue
            frames = {"total": e0.read_day(home, files["total"])}
            for d in plugs:
                frames[d] = e0.read_day(home, files[d]) if d in files else frames["total"].iloc[:0]
            origin = pd.Timestamp(date, tz="UTC").timestamp() * 1000
            b = e0.bin_day(frames, origin)
            b["p15"] = b["q15"] = _ZERO15  # finish_day wants them; the 15 Hz pass reads them again
            binned.append((date, b))
    index = [plugs.index(d) for d in scored]
    lags = []
    for _, b in binned:
        d = e0.finish_day(b, scored)
        if d["valid"].mean() >= e0.VALID_DAY:
            plug_sum = np.nansum(d["plug_p"][:, index], axis=1)
            lags.append(e0.clock_lag(np.where(d["valid"], d["p"], np.nan), plug_sum))
    lag = e0.median_lag(lags)
    kept = []
    for date, b in binned:
        d = e0.finish_day(b, scored, lag)
        if d["valid"].mean() >= e0.VALID_DAY:
            v = d["valid"]
            kept.append(
                (
                    date,
                    v,
                    np.where(v, d["p"], np.nan),
                    np.where(v, d["q"], np.nan),
                    np.where(v[:, None], d["plug_p"], np.nan),
                )
            )
    return {
        "house": house,
        "plugs": plugs,
        "scored": scored,
        "n_days_total": len(binned),
        "dates": [k[0] for k in kept],
        "lag_s": lag,
        "lag_by_day": lags,
        "valid": np.concatenate([k[1] for k in kept]),
        "p": np.concatenate([k[2] for k in kept]).astype(np.float32),
        "q": np.concatenate([k[3] for k in kept]).astype(np.float32),
        "plug_p": np.concatenate([k[4] for k in kept]).astype(np.float32),
    }


def add_15hz(root: Path, c: dict, opener=open_dev) -> dict:
    """Pass 2, day by day (one day of 15 Hz in memory): the pq_15hz arm."""
    parts = {s: [] for s in SETTLES}
    with opener(root, c["house"]) as home:
        members = e0.list_days(home, c["house"])
        for k, date in enumerate(c["dates"]):
            total = e0.read_day(home, members[date]["total"])
            origin = pd.Timestamp(date, tz="UTC").timestamp() * 1000
            p15, q15, _ = e0._bin(total, origin, 15)
            mask = np.repeat(c["valid"][k * DAY : (k + 1) * DAY], 15)
            p15, q15 = (
                np.where(mask, pd.Series(x).ffill(limit=15).to_numpy(np.float32), np.nan)
                for x in (p15, q15)
            )
            for s, e in fifteen_hz_day(p15, q15, k).items():
                parts[s].append(e)
    for s, frames in parts.items():
        c["edges"]["pq_15hz", s] = pd.concat(frames, ignore_index=True)
    return c


def split_name(lock: dict | None) -> str:
    return "dev" if lock is None else "locked"


def build_home(root: Path, house: int, cache_dir: Path, lock: dict | None = None) -> dict:
    """X2 for one home: write limit_cache/dev_XX.pkl (locked_XX.pkl), return the check summary."""
    start = time.time()
    opener = open_dev if lock is None else locked_opener(lock)
    c = add_15hz(root, one_hz_layer(bin_home(root, house, opener)), opener)
    c["seconds"] = time.time() - start
    cache_dir.mkdir(exist_ok=True)
    (cache_dir / f"{split_name(lock)}_{house:02d}.pkl").write_bytes(pickle.dumps(c, protocol=5))
    return home_summary(c)


def refresh_home(root: Path, house: int) -> dict:
    """X2 from the dev cache: redo the 1 Hz layer on the stored seconds, keep the 15 Hz edges."""
    c = load_cache(root, house)
    kept = {k: v for k, v in c["edges"].items() if k[0] == "pq_15hz"}
    c = one_hz_layer(c)
    c["edges"] |= kept
    (root.parent / "limit_cache" / f"dev_{house:02d}.pkl").write_bytes(pickle.dumps(c, protocol=5))
    return home_summary(c)


def check_summary(c: dict) -> dict:
    """L2 output: valid days, true events and eligibility per pair. No metric."""
    return {
        "valid_days": len(c["dates"]),
        "pairs": {
            name: {"true_up": v["up"], "true_down": v["down"], "eligible": eligible(c, name)}
            for name, v in c["check"].items()
        },
    }


def check_home(root: Path, house: int, lock: dict | None = None) -> dict:
    opener = open_dev if lock is None else locked_opener(lock)
    return check_summary(one_hz_layer(bin_home(root, house, opener)))


def home_summary(c: dict) -> dict:
    return {
        "plugs": c["plugs"],
        "scored": c["scored"],
        "n_days_total": c["n_days_total"],
        "valid_days": len(c["dates"]),
        "lag_s": c["lag_s"],
        "lag_by_day": c["lag_by_day"],
        "pairs": c["check"],
        "edges": {f"{arm}/settle{s}": int(len(e)) for (arm, s), e in c["edges"].items()},
        "seconds": c["seconds"],
    }


V0_LIMIT = 0.05  # spec gate V0: median shifted recall and shifted M5
MIN_POS_M3 = 10  # matched up events a pair needs before M3 is reported


def cfg_key(settle: int, dp_min: float) -> str:
    return f"s{settle}_d{int(dp_min)}"


def arm_configs(arm: str, only: dict | None = None) -> list[tuple[int, float]]:
    """The grid of an arm; with only = {arm: cfg key}, just the locked config."""
    grid = [(s, d) for s in settles(arm) for d in DP_MINS]
    return grid if only is None else [g for g in grid if cfg_key(*g) == only[arm]]


def det_edges(c: dict, arm: str, settle: int, dp_min: float) -> pd.DataFrame:
    """Detector edges of an arm. p_1hz reads the pq_1hz edges: E0 picks edges from |dP| only."""
    e = c["edges"]["pq_1hz" if arm == "p_1hz" else arm, settle]
    return e[e["dp"].abs() >= dp_min].reset_index(drop=True)


def _mean(x: np.ndarray) -> float | None:
    return float(np.mean(x)) if len(x) else None


def _diff(a: float | None, b: float | None) -> float | None:
    return None if a is None or b is None else a - b


def recall_row(truth: pd.DataFrame, flags: np.ndarray, control: np.ndarray) -> dict:
    """Recall of the true events, up and down, with the shifted control and M1 = R - R_shift."""
    up = truth["dp"].to_numpy() > 0
    row = {"n_up": int(up.sum()), "n_down": int((~up).sum())}
    for name, mask in (("", np.ones(len(up), bool)), ("_up", up), ("_down", ~up)):
        row["R" + name], row["Rs" + name] = _mean(flags[mask]), _mean(control[mask])
        row["M1" + name] = _diff(row["R" + name], row["Rs" + name])
    return row


def eligible(c: dict, name: str) -> bool:
    return c["check"][name]["up"] >= MIN_UPS and len(c["dates"]) >= MIN_DAYS


def detect_home(c: dict, tau: dict = TAU, only: dict | None = None) -> dict:
    """M1, M1b and the shifted M5 of one home for every arm and detector configuration."""
    rows, m1b = {}, {}
    for arm in ARMS:
        rows[arm], m1b[arm] = {}, {}
        for settle, dp_min in arm_configs(arm, only):
            key, det = cfg_key(settle, dp_min), det_edges(c, arm, settle, dp_min)
            rows[arm][key], hit = {}, np.zeros(len(det), bool)
            for name, truth in c["truth"].items():
                index = match_index(truth, det, tau[arm])
                control = match_flags(truth, det, tau[arm], c["valid"], SHIFT_S)
                hit[index[index >= 0]] = True
                row = recall_row(truth, index >= 0, control)
                m5s = m5_row(c["segments"][name], index >= 0, control)["M5s"]
                rows[arm][key][name] = row | {"eligible": eligible(c, name), "M5s": m5s}
            m1b[arm][key] = {"edges": int(len(det)), "precision": _mean(hit)}
    return {"rows": rows, "m1b": m1b}


def snr_label(snr: np.ndarray) -> np.ndarray:
    index = np.where(np.isnan(snr), 3, np.digitize(np.nan_to_num(snr), SNR_BINS))
    return np.array(["lt3", "3to10", "ge10", "na"])[index]


def m5_row(seg: pd.DataFrame, flags: np.ndarray, control: np.ndarray) -> dict:
    """kWh share of the ON segments whose opening and closing edges are both matched."""
    seg = seg[seg["assess"]]
    kwh, iu, idn = (seg[k].to_numpy() for k in ("kwh", "iu", "id"))
    paired = (iu >= 0) & (idn >= 0)

    def share(f: np.ndarray) -> float | None:
        ok = paired.copy()
        ok[paired] = f[iu[paired]] & f[idn[paired]]
        return float(kwh[ok].sum() / kwh.sum()) if kwh.sum() > 0 else None

    return {
        "M5": share(flags),
        "M5s": share(control),
        "M5_ceiling": share(np.ones(len(flags), bool)),  # a detector that finds every true event
        "segments": int(len(seg)),
        "kwh": float(kwh.sum()),
    }


def selected_metrics(c: dict, selected: dict, tau: dict = TAU) -> dict:
    """M2 (recall by isolation x SNR), M5 and the tau sensitivity at each arm's chosen config."""
    out = {}
    for arm, key in selected.items():
        settle, dp_min = (int(v[1:]) for v in key.split("_"))
        det = det_edges(c, arm, settle, float(dp_min))
        out[arm] = {"m2": {}, "m5": {}, "tau15": {}}
        for name, truth in c["truth"].items():
            flags = match_flags(truth, det, tau[arm])
            control = match_flags(truth, det, tau[arm], c["valid"], SHIFT_S)
            iso = np.where(truth["iso"].to_numpy(), "iso_", "busy_")
            group = np.char.add(iso, snr_label(truth["snr"].to_numpy()))
            out[arm]["m2"][name] = {
                g: [(group == g).sum(), flags[group == g].sum(), control[group == g].sum()]
                for g in np.unique(group)
            }
            out[arm]["m5"][name] = m5_row(c["segments"][name], flags, control)
            wide = match_flags(truth, det, TAU_SENSITIVITY)
            wide_control = match_flags(truth, det, TAU_SENSITIVITY, c["valid"], SHIFT_S)
            out[arm]["tau15"][name] = recall_row(truth, wide, wide_control)
    return out


def _median(values) -> float | None:
    v = [x for x in values if x is not None]
    return float(np.median(v)) if v else None


def config_table(rows_by_home: dict) -> dict:
    """{arm: {cfg: {median_M1, median_R, median_Rs, n_pairs, pairs}}} over eligible pairs."""
    out = {}
    for arm in ARMS:
        out[arm] = {}
        for key in next(iter(rows_by_home.values()))["rows"][arm]:
            pairs = {
                f"{h:02d}/{name}": row
                for h, r in rows_by_home.items()
                for name, row in r["rows"][arm][key].items()
            }
            use = [r for r in pairs.values() if r["eligible"]]
            out[arm][key] = {
                "median_M1": _median(r["M1"] for r in use),
                "median_R": _median(r["R"] for r in use),
                "median_Rs": _median(r["Rs"] for r in use),
                "median_M5s": _median(r["M5s"] for r in use),
                "n_pairs": len(use),
                "pairs": pairs,
            }
    return out


def select_configs(table: dict) -> dict:
    """One config per arm: the highest median M1 on the development homes among the configs that
    pass V0 (median shifted recall and median shifted M5 both <= 0.05; unknown is not a pass); if
    none passes, the highest median M1 overall."""
    out = {}
    for arm, cfgs in table.items():
        passing = {
            k: v
            for k, v in cfgs.items()
            if all(v[m] is not None and v[m] <= V0_LIMIT for m in ("median_Rs", "median_M5s"))
        }
        pool = passing or cfgs
        out[arm] = max(
            pool, key=lambda k: (pool[k]["median_M1"] is not None, pool[k]["median_M1"] or 0)
        )
    return out


def v0(table: dict, selected: dict, m5: dict) -> dict:
    """Spec V0: median shifted recall <= 0.05 and median shifted M5 <= 0.05, per arm."""
    out = {}
    for arm, key in selected.items():
        pairs = {k: r for k, r in table[arm][key]["pairs"].items() if r["eligible"]}
        rs = _median(r["Rs"] for r in pairs.values())
        ms = _median(m5[arm][k]["M5s"] for k in pairs)
        out[arm] = {
            "median_Rs": rs,
            "median_M5s": ms,
            "valid": rs is not None and ms is not None and rs <= V0_LIMIT and ms <= V0_LIMIT,
        }
    return out


def load_cache(root: Path, house: int, lock: dict | None = None) -> dict:
    """The cache of a development home, or (with a signed lock) of a home the lock lists."""
    if lock is None and house not in DEV_HOMES:
        raise PermissionError(f"home {house} is not a development home")
    if lock is not None and (house not in LOCKED_ALLOWED or house not in lock["locked_homes"]):
        raise PermissionError(f"home {house} is not in the signed lock")
    path = root.parent / "limit_cache" / f"{split_name(lock)}_{house:02d}.pkl"
    return pickle.loads(path.read_bytes())  # written by build_home: a trusted local file


def homes_of(lock: dict | None) -> tuple[int, ...]:
    return DEV_HOMES if lock is None else tuple(lock["locked_homes"])


def out_name(lock: dict | None, stem: str) -> str:
    return stem if lock is None else f"locked_{stem}"


def stage_detect(root: Path, out: Path, lock: dict | None = None) -> None:
    start = time.time()
    homes = homes_of(lock)
    only = None if lock is None else lock["detector_config_per_arm"]
    rows = {h: detect_home(load_cache(root, h, lock), only=only) for h in homes}
    table = config_table(rows)
    selected = select_configs(table) if lock is None else dict(only)
    metrics = {h: selected_metrics(load_cache(root, h, lock), selected) for h in homes}
    m5 = {
        arm: {f"{h:02d}/{n}": r for h in homes for n, r in metrics[h][arm]["m5"].items()}
        for arm in ARMS
    }
    wide = {
        arm: {f"{h:02d}/{n}": r for h in homes for n, r in metrics[h][arm]["tau15"].items()}
        for arm in ARMS
    }
    elig = {
        arm: {k for k, r in table[arm][selected[arm]]["pairs"].items() if r["eligible"]}
        for arm in ARMS
    }
    result = {
        "tau_s": TAU,
        "selected": selected,
        "configs": {
            arm: {k: {kk: vv for kk, vv in v.items() if kk != "pairs"} for k, v in cfgs.items()}
            for arm, cfgs in table.items()
        },
        "pairs": {arm: table[arm][selected[arm]]["pairs"] for arm in ARMS},
        "pairs_all_configs": {
            arm: {k: v["pairs"] for k, v in cfgs.items()} for arm, cfgs in table.items()
        },
        "m1b": {
            arm: {f"{h:02d}": rows[h]["m1b"][arm][selected[arm]] for h in homes} for arm in ARMS
        },
        "m2": {
            arm: {f"{h:02d}/{n}": g for h in homes for n, g in metrics[h][arm]["m2"].items()}
            for arm in ARMS
        },
        "m5": m5,
        "v0": v0(table, selected, m5),
        "tau15": {
            arm: {
                "median_M1": _median(wide[arm][k]["M1"] for k in elig[arm]),
                "median_Rs": _median(wide[arm][k]["Rs"] for k in elig[arm]),
                "pairs": wide[arm],
            }
            for arm in ARMS
        },
        "seconds": time.time() - start,
    }
    dump(out / out_name(lock, "x3_detect.json"), result)


def parse_cfg(key: str) -> tuple[int, float]:
    settle, dp_min = key[1:].split("_d")
    return int(settle), float(dp_min)


def ident_home(c: dict, selected: dict, tau: dict = TAU) -> dict:
    """Up edges of each arm at its chosen config, labelled per eligible pair (X = matched to X)."""
    samples, trans15 = {}, np.empty((0, 2))
    for arm, key in selected.items():
        settle, dp_min = parse_cfg(key)
        det = det_edges(c, arm, settle, dp_min)
        up = det[det["dp"] > 0]
        if arm == "pq_15hz":
            up = up[np.isfinite(up["overshoot"]) & np.isfinite(up["settle_s"])]
            trans15 = up[["overshoot", "settle_s"]].to_numpy()
        up = up.reset_index(drop=True)
        samples[arm] = {}
        for name, truth in c["truth"].items():
            if not eligible(c, name):
                continue
            ups = truth[truth["dp"] > 0]
            index = match_index(ups, up, tau[arm])
            y = np.zeros(len(up), bool)
            y[index[index >= 0]] = True
            # X's own events beside a hole in the total are undefined: out of M3, so the edges
            # that match them are in neither class (they would be size-matched "other" negatives)
            und = c["undefined"][name]
            rest = np.flatnonzero(~y)
            lost = match_index(und[und["dp"] > 0], up.iloc[rest], tau[arm])
            keep = np.ones(len(up), bool)
            keep[rest[lost[lost >= 0]]] = False
            size = up["dp"].to_numpy()
            mid = np.median(size[y]) if y.any() else np.nan
            hard = ~y & (size >= HARD_LOW * mid) & (size <= HARD_HIGH * mid)
            trans = up[["overshoot", "settle_s"]].to_numpy() if arm == "pq_15hz" else None
            samples[arm][name] = {
                "dp": size[keep],
                "dq": up["dq"].to_numpy()[keep],
                "trans": None if trans is None else trans[keep],
                "y": y[keep],
                "t": up["t"].to_numpy()[keep],
                "day": up["day"].to_numpy()[keep],
                "hard": hard[keep],
                "n_true_up": int(len(ups)),
                "days": len(c["dates"]),
            }
    return {"samples": samples, "trans15": trans15}


def ident_pair(arm: str, s: dict, scale: np.ndarray | None) -> dict:
    """M3 (leave-one-day-out kNN ceiling) and M4 (events needed) of one pair and arm."""
    y = s["y"]
    row = {
        "n_pos": int(y.sum()),
        "n_true_up": s["n_true_up"],
        "days": s["days"],
        "m3": None,
        "m4": None,
    }
    if y.sum() < MIN_POS_M3:
        return row
    x = features(s["dp"], s["dq"], arm, s["trans"], scale)
    row["m3"] = ability(lodo_scores(x, y, s["day"]), y, s["hard"])
    if s["days"] >= MIN_DAYS_M4:
        curve = tpr_curve(x, y, s["day"], s["t"], s["hard"])
        feasible = [n for n, v in curve.items() if v is not None]
        rate = float(y.sum() / s["days"])
        need = n90(curve)
        row["m4"] = {
            "curve": {str(n): v for n, v in curve.items()},
            "n_max": max(feasible) if feasible else None,
            "n90": need,
            "events_per_day": rate,
            "days_n90": None if need is None else need / rate,
        }
    return row


def _ident_job(job: tuple) -> tuple[str, str, dict]:
    arm, key, sample, scale = job
    return arm, key, ident_pair(arm, sample, scale)


def stage_ident(root: Path, out: Path, workers: int, lock: dict | None = None) -> None:
    start = time.time()
    if lock is None:
        selected = json.loads((out / "x3_detect.json").read_text())["selected"]
    else:  # config and scale come from the signed lock, never from the data or an unhashed file
        selected = lock["detector_config_per_arm"]
    per_home = {h: ident_home(load_cache(root, h, lock), selected) for h in homes_of(lock)}
    if lock is None:
        pooled = np.concatenate([v["trans15"] for v in per_home.values()])
        scale = pooled.std(axis=0)  # locked at X4: pooled std of the two transient features
    else:
        scale = np.array([lock["norm_15hz"]["overshoot_std"], lock["norm_15hz"]["settle_std"]])
    jobs = [
        (arm, f"{h:02d}/{name}", sample, scale if arm == "pq_15hz" else None)
        for h, v in per_home.items()
        for arm, pairs in v["samples"].items()
        for name, sample in pairs.items()
    ]
    result = {arm: {} for arm in ARMS}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for arm, key, row in pool.map(_ident_job, jobs):
            result[arm][key] = row
    payload = {
        "selected": selected,
        "norm_15hz": {"overshoot_std": float(scale[0]), "settle_std": float(scale[1])},
        "arms": result,
        "seconds": time.time() - start,
    }
    dump(out / out_name(lock, "x4_ident.json"), payload)


PLATEAU_MIN = 0.10  # TPR at n_max below this is chance level: n90 means nothing
DAYS_GATE = 21
C6_GATE = {"M1": 0.60, "M3": 0.50, "M5_ratio": 0.80}  # M5 / ceiling M5, pre-lock design change A1
GATES = {"C1": 0.10, "C2": 0.05, "C3": 0.05, "C4": 0.10}
CLASS_N = 3


def cls_of(key: str) -> str:
    return key.split("/", 1)[1]


def pair_table(x3: dict, x4: dict) -> dict:
    """{arm: {pair: row}} of the eligible pairs with M1, M5 and M3/M4 joined."""
    out = {}
    for arm in ARMS:
        out[arm] = {}
        for key, row in x3["pairs"][arm].items():
            if not row["eligible"]:
                continue
            m3, m4 = x4["arms"][arm][key]["m3"], x4["arms"][arm][key]["m4"]
            plateau = None if not m4 or m4["n_max"] is None else m4["curve"][str(m4["n_max"])]
            out[arm][key] = row | {
                "M5": x3["m5"][arm][key]["M5"],
                "M5s": x3["m5"][arm][key]["M5s"],
                "M5_ceiling": x3["m5"][arm][key]["M5_ceiling"],
                "n_pos": x4["arms"][arm][key]["n_pos"],
                "days": x4["arms"][arm][key]["days"],
                "tpr_hard": m3 and m3["tpr_hard"],
                "auc_hard": m3 and m3["auc_hard"],
                "tpr_all": m3 and m3["tpr_all"],
                "auc_all": m3 and m3["auc_all"],
                "m4": m4,
                "plateau": plateau,
            }
    return out


def paired(table: dict, a: str, b: str, field: str) -> dict:
    """Per-home differences of a field (arm a minus arm b) over pairs where both exist."""
    out: dict[str, list] = {}
    for key, row in table[a].items():
        other = table[b].get(key)
        if other and row[field] is not None and other[field] is not None:
            out.setdefault(key.split("/")[0], []).append(row[field] - other[field])
    return out


def holm(p: list[float]) -> list[float]:
    order = np.argsort(p)
    adj, running = [0.0] * len(p), 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def iso_gap(x3: dict, arm: str) -> dict:
    """C4 input: per home, net recall (recall - shifted) isolated minus busy, per pair."""
    out: dict[str, list] = {}
    for key, groups in x3["m2"][arm].items():
        if not x3["pairs"][arm][key]["eligible"]:
            continue
        net = {}
        for tag in ("iso", "busy"):
            n = sum(v[0] for g, v in groups.items() if g.startswith(tag))
            hit = sum(v[1] - v[2] for g, v in groups.items() if g.startswith(tag))
            net[tag] = (hit / n, n) if n else (None, 0)
        if net["iso"][1] >= 5 and net["busy"][1] >= 5:
            out.setdefault(key.split("/")[0], []).append(net["iso"][0] - net["busy"][0])
    return out


ALPHA = 0.05  # Holm-adjusted level of the three primary comparisons
PRIMARY = ("C1", "C2", "C3")


def gate(per_home: dict, floor: float, holm_p: float | None = None, ci: dict | None = None) -> dict:
    """Median over the floor and CI lower bound > 0; a primary gate also needs Holm p < ALPHA."""
    ci = ci or boot_ci(per_home)
    n = sum(len(v) for v in per_home.values())
    ok = ci["median"] >= floor and ci["lo"] > 0 and (holm_p is None or holm_p < ALPHA)
    out = ci | {"n_pairs": n, "width": ci["hi"] - ci["lo"], "pass": bool(ok)}
    return out if holm_p is None else out | {"holm_p": holm_p}


def primary_gates(per_home: dict) -> dict:
    """C1-C3: bootstrap by home, p Holm-adjusted over the three tests, decided by gate()."""
    cis = {k: boot_ci(per_home[k]) for k in PRIMARY}
    adjusted = holm([cis[k]["p"] for k in PRIMARY])
    return {
        k: gate(per_home[k], GATES[k], p, cis[k]) for k, p in zip(PRIMARY, adjusted, strict=True)
    }


def n_gate(classes_ok: list[str]) -> dict:
    return {"classes_passing_c6_at_pq_1hz": classes_ok, "pass": len(classes_ok) >= CLASS_N}


def class_summary(table: dict, arm: str) -> dict:
    out = {}
    for cls in sorted({cls_of(k) for k in table[arm]}):
        rows = [r for k, r in table[arm].items() if cls_of(k) == cls]
        med = {
            "M1": _median(r["M1"] for r in rows),
            # a pair whose M3 cannot be evaluated (< 10 matched events) counts as 0
            "M3": _median(0.0 if r["tpr_hard"] is None else r["tpr_hard"] for r in rows),
            "M5": _median(r["M5"] for r in rows),
            "M5_ceiling": _median(r["M5_ceiling"] for r in rows),
            "M5_ratio": _median(
                r["M5"] / r["M5_ceiling"] for r in rows if r["M5"] is not None and r["M5_ceiling"]
            ),
        }
        # C5 denominator: every pair with >= 14 days; no m4, no n90 (n = 80 not run) is not reached
        long = [r["m4"] for r in rows if r["days"] >= MIN_DAYS_M4]
        reached = [
            bool(m4)
            and m4["n90"] is not None
            and m4["days_n90"] <= DAYS_GATE
            and (m4["curve"][str(m4["n_max"])] or 0) >= PLATEAU_MIN
            for m4 in long
        ]
        out[cls] = {
            "n_pairs": len(rows),
            "n_with_m3": sum(r["tpr_hard"] is not None for r in rows),
            "m3_missing": [
                k for k, r in table[arm].items() if cls_of(k) == cls and r["tpr_hard"] is None
            ],
            **med,
            "c6": all(med[k] is not None and med[k] >= C6_GATE[k] for k in C6_GATE),
            "c5": {
                "n_pairs": len(long),
                "n_ok": int(sum(reached)),
                "pass": bool(reached) and sum(reached) >= 0.8 * len(reached),
            },
        }
    return out


def stage_report(out: Path, lock: dict | None = None) -> None:
    start = time.time()
    x2, x3, x4 = (
        json.loads((out / out_name(lock, f"{n}.json")).read_text())
        for n in ("x2_events", "x3_detect", "x4_ident")
    )
    table = pair_table(x3, x4)
    arms = {}
    for arm in ARMS:
        rows = list(table[arm].values())
        arms[arm] = {
            "config": x3["selected"][arm],
            "v0": x3["v0"][arm],
            "n_pairs": len(rows),
            "median": {
                k: _median(r[k] for r in rows)
                for k in (
                    "R",
                    "Rs",
                    "M1",
                    "M1_up",
                    "M1_down",
                    "M5",
                    "M5s",
                    "M5_ceiling",
                    "tpr_hard",
                    "auc_hard",
                    "tpr_all",
                    "auc_all",
                )
            },
            "median_m1b": _median(v["precision"] for v in x3["m1b"][arm].values()),
            "tau15": {k: x3["tau15"][arm][k] for k in ("median_M1", "median_Rs")},
            "classes": class_summary(table, arm),
        }
    c = primary_gates(
        {
            "C1": paired(table, "p_1hz", "p_15s", "M1"),
            "C2": paired(table, "pq_1hz", "p_1hz", "tpr_hard"),
            "C3": paired(table, "pq_15hz", "pq_1hz", "tpr_hard"),
        }
    )
    c["C4"] = gate(iso_gap(x3, "pq_1hz"), GATES["C4"])  # not primary: no Holm
    q = {
        k: gate(paired(table, "pq_1hz", "p_1hz", k), 0.0)
        for k in ("auc_hard", "tpr_all", "auc_all")
    }
    classes_ok = [k for k, v in arms["pq_1hz"]["classes"].items() if v["c6"]]
    result = {
        "title": "Design on the development homes: not evidence" if lock is None else "Locked run",
        "lock": None if lock is None else lock["hashes"] | {"signer": lock["signer"]},
        "runtime_s": {
            "events": x2["seconds"],
            "detect": x3["seconds"],
            "ident": x4["seconds"],
            "report": time.time() - start,
        },
        "arms": arms,
        "gates": c,
        "q_other_scalars": q,
        "N": n_gate(classes_ok),
        "norm_15hz": x4["norm_15hz"],
        "pairs": table,
    }
    dump(out / ("dev-results.json" if lock is None else "results.json"), result)
    marker = "<!-- tables -->"
    path = out / ("dev-report.md" if lock is None else "report.md")
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    keep = (
        old.split(marker)[0]
        if marker in old
        else "# Thiết kế trên hộ phát triển (không phải bằng chứng)\n\n"
        if lock is None
        else "# Kết quả chạy khóa\n\n"
    )
    path.write_text(keep + marker + "\n" + report_tables(result, x3) + "\n", encoding="utf-8")


def _f(v, digits: int = 2) -> str:
    return "-" if v is None else f"{v:.{digits}f}"


def report_tables(res: dict, x3: dict) -> str:
    arms = res["arms"]
    passing = res["N"]["classes_passing_c6_at_pq_1hz"]
    lines = [
        "## Bảng số liệu (tự sinh từ dev-results.json)",
        "",
        "### Bốn nhánh",
        "",
        "| Nhánh | Cấu hình | V0 R^dịch | V0 M5^dịch | V0 | Trung vị M1 | M1 lên | M1 xuống "
        "| M1b | M3(ii) TPR | M3(ii) AUC | M5 | Trần M5 |",
        "|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm, a in arms.items():
        m = a["median"]
        lines.append(
            f"| {arm} | {a['config']} | {_f(a['v0']['median_Rs'])} | {_f(a['v0']['median_M5s'])} "
            f"| {'đạt' if a['v0']['valid'] else 'trượt'} | {_f(m['M1'])} | {_f(m['M1_up'])} "
            f"| {_f(m['M1_down'])} | {_f(a['median_m1b'])} | {_f(m['tpr_hard'])} "
            f"| {_f(m['auc_hard'])} | {_f(m['M5'])} | {_f(m['M5_ceiling'])} |"
        )
    lines += [
        "",
        "### Theo lớp (trung vị các cặp): M1 / M3(ii) TPR / M5 / trần M5 / M5 theo trần",
        "",
        "| Lớp | Cặp | " + " | ".join(arms) + " |",
        "|---|---:|" + "---|" * len(arms),
    ]
    for cls in sorted({c for a in arms.values() for c in a["classes"]}):
        cells = []
        for a in arms.values():
            v = a["classes"].get(cls)
            cells.append(
                "-"
                if not v
                else " / ".join(_f(v[k]) for k in ("M1", "M3", "M5", "M5_ceiling", "M5_ratio"))
                + (" (C6)" if v["c6"] else "")
            )
        n = next(a["classes"][cls]["n_pairs"] for a in arms.values() if cls in a["classes"])
        lines.append(f"| {cls} | {n} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "### M4: số sự kiện và số ngày để chạm 90% giá trị ở n = 80 (theo cặp, chỉ hộ ≥14 ngày)",
        "",
    ]
    lines += ["| Cặp | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    for key in sorted(res["pairs"]["pq_1hz"], key=lambda k: (cls_of(k), k)):
        cells = []
        for arm in arms:
            row = res["pairs"][arm].get(key)
            m4 = row and row["m4"]
            if not m4:
                cells.append("-")
            elif m4["n90"] is None:
                cells.append(f"n90 không đánh giá được (n lớn nhất khả thi {m4['n_max'] or '-'})")
            elif (row["plateau"] or 0) < PLATEAU_MIN:
                cells.append(f"không có trần (TPR {_f(row['plateau'])})")
            else:
                cells.append(
                    f"n90 {m4['n90']}, {_f(m4['days_n90'], 1)} ngày, trần {_f(row['plateau'])}, "
                    f"n lớn nhất {m4['n_max']}"
                )
        if any(c != "-" for c in cells):
            lines.append(f"| {key} | " + " | ".join(cells) + " |")
    lines += ["", "### Cổng đăng ký trước (trên hộ phát triển, chỉ để xem độ rộng CI)", ""]
    lines += [
        "| Cổng | Trung vị | CI 95% | Rộng | Ngưỡng | Cặp | p (Holm) | Đạt |",
        "|---|---:|---|---:|---:|---:|---:|---|",
    ]
    for k, g in res["gates"].items():
        lines.append(
            f"| {k} | {_f(g['median'], 3)} | [{_f(g['lo'], 3)}; {_f(g['hi'], 3)}] "
            f"| {_f(g['width'], 3)} | {GATES[k]} | {g['n_pairs']} | {_f(g.get('holm_p'), 3)} "
            f"| {'có' if g['pass'] else 'không'} |"
        )
    lines += [
        "",
        f"Cổng N: C6 qua ở pq_1hz cho {len(passing)} lớp "
        f"({', '.join(passing) or 'không lớp nào'}); cần ≥{CLASS_N}.",
        "",
        "### C5 theo lớp (≥80% cặp đủ ≥14 ngày có n90 ≤ 21 ngày; mẫu số là mọi cặp đủ ngày)",
        "",
        "| Lớp | " + " | ".join(arms) + " |",
        "|---|" + "---|" * len(arms),
    ]
    for cls in sorted({c for a in arms.values() for c in a["classes"]}):
        cells = []
        for a in arms.values():
            v = a["classes"].get(cls, {}).get("c5")
            cells.append("-" if not v or not v["n_pairs"] else f"{v['n_ok']}/{v['n_pairs']}")
        lines.append(f"| {cls} | " + " | ".join(cells) + " |")
    lines += ["", "### Cặp không đánh giá được M3 (tính 0 ở C6)", ""]
    for arm, a in arms.items():
        miss = [f"{k}" for c in a["classes"].values() for k in c["m3_missing"]]
        lines.append(f"- {arm}: {', '.join(miss) or 'không'}")
    lines += [
        "",
        f"Thời gian chạy (s): {json.dumps({k: round(v) for k, v in res['runtime_s'].items()})}",
    ]
    return "\n".join(lines)


def _nulled(value, path: str, bad: list[str]):
    if hasattr(value, "item"):  # numpy scalar
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        bad.append(path)
        return None
    if isinstance(value, dict):
        return {k: _nulled(v, f"{path}.{k}" if path else str(k), bad) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_nulled(v, f"{path}.{i}" if path else str(i), bad) for i, v in enumerate(value)]
    return value


def dump(path: Path, obj: dict) -> None:
    """NaN/inf become null, listed under 'unevaluable': a locked report must not crash."""
    bad: list[str] = []
    obj = _nulled(obj, "", bad)
    if bad:
        obj["unevaluable"] = bad
    path.write_text(json.dumps(obj, indent=2, allow_nan=False, default=e0._plain) + "\n")


def _build(args: tuple) -> tuple[int, dict]:
    root, house, cache_dir, lock = args
    return house, build_home(root, house, cache_dir, lock)


def _refresh(args: tuple) -> tuple[int, dict]:
    root, house = args
    return house, refresh_home(root, house)


def stage_events(
    root: Path, out: Path, workers: int, lock: dict | None = None, from_cache: bool = False
) -> None:
    start = time.time()
    if from_cache and lock is not None:
        raise ValueError("--from-cache is for the development homes")
    if from_cache:
        jobs, fn = [(root, h) for h in DEV_HOMES], _refresh
    else:
        cache_dir = root.parent / "limit_cache"
        jobs, fn = [(root, h, cache_dir, lock) for h in homes_of(lock)], _build
    with ProcessPoolExecutor(max_workers=workers) as pool:
        homes = dict(pool.map(fn, jobs))
    result = {
        "homes": {f"{h:02d}": homes[h] for h in sorted(homes)},
        "seconds": time.time() - start,
    }
    dump(out / out_name(lock, "x2_events.json"), result)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# the numbers of the locked run: all in this file (hashed), echoed in lock.json
LOCK_CONSTANTS = (
    "THETA_FLOOR THETA_FRAC TRUTH_SETTLE EDGE_FLOOR SETTLES DP_MINS TAU TAU_SENSITIVITY MATCH_REL "
    "MATCH_ABS ISO_S ISO_OWN_S REF_W SNR_BINS KNN_K FPR HARD_LOW HARD_HIGH NS MIN_UPS MIN_DAYS "
    "MIN_DAYS_M4 MIN_TEST_POS MIN_POS_M3 SEGMENT_TOL_S DROPOUT_S DROPOUT_TOL BRIDGE_S HOLE_S "
    "SLOT_MIN_VALID OVERSHOOT_CAP FEATURE_WINDOW SHIFT_S BOOT_N BOOT_SEED V0_LIMIT PLATEAU_MIN "
    "DAYS_GATE C6_GATE GATES ALPHA CLASS_N"
).split()


def lock_constants() -> dict:
    return {name: globals()[name] for name in LOCK_CONSTANTS}


def draft_lock(selected: dict, norm: dict, repo: Path = REPO) -> dict:
    """The unsigned lock for the user to review and sign (signed, signer, date are theirs)."""
    return {
        "status": "DRAFT, not signed. Only the user sets signed, signer and date.",
        "signed": False,
        "signer": None,
        "date": None,
        "hashes": {rel: sha256(repo / rel) for rel in LOCK_FILES},
        "locked_homes": list(LOCKED_ALLOWED),
        "classes": list(CLASS_LIST),
        "constants": json.loads(json.dumps(lock_constants())),
        "detector_config_per_arm": selected,
        "norm_15hz": norm,
    }


def load_lock(path: Path, repo: Path = REPO) -> dict:
    """The signed lock, or LockError. Reads no data path: only lock.json and the hashed files."""
    if not path.is_file():
        raise LockError(f"{path}: missing. Only the user signs lock.json")
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise LockError(f"{path}: not JSON") from e
    if lock.get("signed") is not True:
        raise LockError("lock.json is not signed")
    for k in ("signer", "date"):
        if not isinstance(lock.get(k), str) or not lock[k].strip():
            raise LockError(f"lock.json: {k} is missing")
    hashes = lock.get("hashes")
    if not isinstance(hashes, dict) or set(hashes) != set(LOCK_FILES):
        raise LockError(f"lock.json: hashes must cover exactly {list(LOCK_FILES)}")
    for rel in LOCK_FILES:
        try:
            same = sha256(repo / rel) == hashes[rel]
        except OSError as e:
            raise LockError(f"{rel}: unreadable") from e
        if not same:
            raise LockError(f"{rel}: differs from the signed hash")
    homes = lock.get("locked_homes")
    if not isinstance(homes, list) or not homes or len(set(homes)) != len(homes):
        raise LockError("lock.json: locked_homes must be a non-empty list without repeats")
    if not all(isinstance(h, int) and h in LOCKED_ALLOWED for h in homes):
        raise LockError(f"lock.json: locked_homes must be among {list(LOCKED_ALLOWED)}")
    config = lock.get("detector_config_per_arm")
    if not isinstance(config, dict) or set(config) != set(ARMS):
        raise LockError("lock.json: detector_config_per_arm must name every arm")
    for arm, key in config.items():
        if key not in {cfg_key(*g) for g in arm_configs(arm)}:
            raise LockError(f"lock.json: {key} is not a config of {arm}")
    norm = lock.get("norm_15hz")
    names = ("overshoot_std", "settle_std")
    if not isinstance(norm, dict) or not all(
        isinstance(norm.get(k), int | float) and 0 < norm[k] < float("inf") for k in names
    ):
        raise LockError("lock.json: norm_15hz needs positive overshoot_std and settle_std")
    if lock.get("constants") != json.loads(json.dumps(lock_constants())):
        raise LockError("lock.json: constants differ from the code")
    return lock


def stage_check(root: Path, out: Path, lock: dict | None) -> None:
    """L2: valid days, true events, eligible pairs. Prints no metric."""
    summary = {f"{h:02d}": check_home(root, h, lock) for h in homes_of(lock)}
    text = json.dumps(summary, indent=2) + "\n"
    (out / f"{split_name(lock)}-check.json").write_text(text)
    print(text)


def _log_locked_open(out: Path, reason: str | None) -> None:
    """The locked homes open once: a second events run needs a written reason, kept in the log."""
    path = out / "locked-run-log.json"
    log = json.loads(path.read_text()) if path.exists() else []
    if log and not (reason and reason.strip()):
        raise LockError("locked homes were already opened: give --rerun-reason to run again")
    log.append({"stage": "events", "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "reason": reason})
    path.write_text(json.dumps(log, indent=2) + "\n")


def stage_lock_draft(out: Path, repo: Path = REPO) -> None:
    selected = json.loads((out / "x3_detect.json").read_text())["selected"]
    norm = json.loads((out / "x4_ident.json").read_text())["norm_15hz"]
    dump(out / "lock.json.draft", draft_lock(selected, norm, repo))


def run(
    root: Path,
    out: Path,
    split: str,
    stage: str | None,
    workers: int = 3,
    check: bool = False,
    repo: Path = REPO,
    from_cache: bool = False,
    rerun_reason: str | None = None,
) -> None:
    # the lock is checked before anything else: no data path is built on a locked run without it
    lock = load_lock(out / "lock.json", repo) if split == "locked" else None
    if lock is not None and stage == "events" and not check:
        _log_locked_open(out, rerun_reason)
    if check:
        stage_check(root, out, lock)
    elif stage == "events":
        stage_events(root, out, workers, lock, from_cache)
    elif stage == "detect":
        stage_detect(root, out, lock)
    elif stage == "ident":
        stage_ident(root, out, workers, lock)
    elif stage == "report":
        stage_report(out, lock)
    elif stage == "lock-draft" and lock is None:
        stage_lock_draft(out, repo)
    else:
        raise ValueError(f"nothing to run: stage={stage}, split={split}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="folder with the enertalk zips")
    parser.add_argument("out", type=Path, help="docs/work/2026-12-02-nilm-limit")
    parser.add_argument("--split", choices=("dev", "locked"), required=True)
    parser.add_argument("--stage", choices=("events", "detect", "ident", "report", "lock-draft"))
    parser.add_argument("--check", action="store_true", help="valid days, true events, pairs only")
    parser.add_argument("--from-cache", action="store_true", help="events: redo from dev cache")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--rerun-reason", help="locked events: why the homes are opened again")
    args = parser.parse_args()
    if not (args.check or args.stage):
        parser.error("give --stage or --check")
    run(
        args.root,
        args.out,
        args.split,
        args.stage,
        args.workers,
        args.check,
        from_cache=args.from_cache,
        rerun_reason=args.rerun_reason,
    )


if __name__ == "__main__":
    main()
