import hashlib
import json
import zipfile

import numpy as np
import pandas as pd
import pytest

from scripts.nilm_e0 import (
    DAY,
    align_day,
    arm_signal,
    attribute,
    clock_lag,
    coverage,
    decide,
    detect,
    finish_day,
    gt_runs,
    link_precision,
    load_home,
    median_lag,
    open_home,
    q_alternatives,
    q_gate,
    read_day,
    require_q,
    shift_control,
)


def _zip(tmp_path, house, members):
    root = tmp_path / "zips"
    root.mkdir()
    path = root / f"enertalk-dataset-{house:02d}.zip"
    with zipfile.ZipFile(path, "w") as file:
        for name, data in members.items():
            file.writestr(name, data)
    digest = hashlib.md5(path.read_bytes()).hexdigest()
    manifest = [{"name": path.name, "size": path.stat().st_size, "md5": digest}]
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    return root


@pytest.mark.parametrize("house", [0, 1, 5, 21])
def test_locked_homes_raise_before_any_path_is_built(tmp_path, house):
    with pytest.raises(PermissionError):
        open_home(tmp_path / "missing", house)


def test_member_outside_the_home_folder_is_rejected(tmp_path):
    root = _zip(tmp_path, 2, {"02/20161003/00_total.parquet.gzip": b"x", "05/a": b"y"})
    with pytest.raises(PermissionError, match="05/a"):
        open_home(root, 2)


def test_zip_with_wrong_md5_is_refused(tmp_path):
    root = _zip(tmp_path, 2, {"02/x": b"x"})
    (tmp_path / "manifest.json").write_text(
        json.dumps([{"name": "enertalk-dataset-02.zip", "size": 1, "md5": "0" * 32}])
    )
    with pytest.raises(ValueError, match="incomplete"):
        open_home(root, 2)


def test_read_day_checks_columns_and_sorts(tmp_path, monkeypatch):
    # the api image has no pyarrow: members hold JSON and read_parquet is replaced
    monkeypatch.setattr(pd, "read_parquet", lambda buffer: pd.read_json(buffer))
    good = pd.DataFrame(
        {"active_power": [2.0, 1.0], "reactive_power": [0.0, 0.0], "timestamp": [2.0, 1.0]}
    )
    bad = good.drop(columns="reactive_power")
    root = _zip(
        tmp_path,
        2,
        {
            "02/20161003/00_total.parquet.gzip": good.to_json(),
            "02/20161003/01_fridge.parquet.gzip": bad.to_json(),
        },
    )
    with open_home(root, 2) as home:
        assert read_day(home, "02/20161003/00_total.parquet.gzip")["timestamp"].tolist() == [1, 2]
        with pytest.raises(ValueError, match="reactive_power"):
            read_day(home, "02/20161003/01_fridge.parquet.gzip")


def _samples(seconds, rate, p, q=0.0):
    t = np.arange(0, seconds * 1000, 1000 / rate)
    return pd.DataFrame(
        {"timestamp": t, "active_power": np.full(len(t), p), "reactive_power": np.full(len(t), q)}
    )


def test_seconds_with_too_few_total_samples_or_no_plug_sample_are_invalid():
    total = _samples(DAY, 15, 500.0, 40.0)
    total = total[~total["timestamp"].between(10_000, 10_999)]  # second 10: no samples
    total = total[~((total["timestamp"] >= 20_000) & (total["timestamp"] < 21_000))].pipe(
        lambda f: pd.concat(
            [f, _samples(1, 9, 500.0).assign(timestamp=lambda g: g.timestamp + 20_000)]
        )
    )  # second 20: 9 samples
    fridge = _samples(DAY, 1, 100.0)
    fridge = fridge[fridge["timestamp"] != 30_000]  # second 30: no plug sample
    day = align_day({"total": total, "fridge": fridge}, 0, ["fridge"])
    invalid = np.flatnonzero(~day["valid"])
    assert invalid.tolist() == [10, 20, 30]
    assert day["p"][0] == 500 and day["q"][0] == 40 and day["plug_p"][0, 0] == 100
    assert len(day["p15"]) == DAY * 15 and np.isnan(day["p15"][10 * 15])
    assert np.isnan(day["p_15s"][0]) and day["p_15s"][3] == 500


def test_clock_lag_finds_a_planted_three_second_delay():
    rng = np.random.default_rng(3)
    plugs = np.repeat(rng.choice([0.0, 100.0, 250.0], 600), 20)
    total = 300 + np.concatenate([np.zeros(3), plugs[:-3]])
    assert clock_lag(total, plugs) == 3
    assert clock_lag(plugs, total) == -3


def test_plugs_shifted_by_the_clock_lag_leave_the_first_seconds_invalid():
    day = align_day({"total": _samples(60, 15, 500.0), "fridge": _samples(60, 1, 100.0)}, 0, [])
    shifted = finish_day(day, ["fridge"], lag=3)
    assert np.flatnonzero(~shifted["valid"][:60]).tolist() == [0, 1, 2]


def test_gt_runs_merge_short_off_gaps_and_drop_short_runs():
    p = np.zeros(1000)
    p[0:100] = p[160:300] = 80  # 60 s gap: one run
    p[500:520] = 80  # 20 s: dropped
    p[700:800] = 14  # under 15 W
    assert gt_runs(p).tolist() == [[0, 300]]


def test_gt_runs_of_an_idle_plug_is_empty():
    assert gt_runs(np.zeros(500)).shape == (0, 2)
    assert gt_runs(np.full(500, np.nan)).shape == (0, 2)


def _day(p, q):
    """A finished day from per-second P and Q, every second valid."""
    p15, q15 = np.repeat(p, 15).astype(np.float32), np.repeat(q, 15).astype(np.float32)
    return {"p": p, "q": q, "p15": p15, "q15": q15, "p_15s": p.reshape(-1, 15).mean(axis=1)}


@pytest.mark.parametrize("arm", ["p_15s", "p_1hz", "pq_1hz", "pq_15hz"])
def test_square_wave_gives_one_run_with_its_size_in_every_arm(arm):
    p, q = np.full(3600, 500.0), np.zeros(3600)
    p[600:1800] += 100
    q[600:1800] += 40
    runs = detect(*arm_signal(_day(p, q), arm), dp_min=30, settle=5, tol=0.15)
    assert len(runs) == 1
    assert runs["dp"][0] == pytest.approx(100, rel=0.05)
    assert runs["start"][0] == pytest.approx(600, abs=15)
    assert runs["end"][0] == pytest.approx(1800, abs=15)
    if arm.startswith("pq"):
        assert runs["dq"][0] == pytest.approx(40, rel=0.05)


def test_overlapping_loads_give_two_runs():
    p = np.full(4500, 500.0)
    p[1000:3000] += 200
    p[2000:2500] += 300
    runs = detect(*arm_signal(_day(p, np.zeros(4500)), "p_1hz"), dp_min=30, settle=2, tol=0.15)
    assert sorted(zip(runs["start"], runs["end"], runs["dp"], strict=True)) == [
        (1000, 3000, 200),
        (2000, 2500, 300),
    ]


def test_reactive_power_separates_loads_with_equal_active_power():
    p, q = np.full(4500, 500.0), np.zeros(4500)
    p[1000:3000] += 200
    p[2000:2500] += 200
    q[2000:2500] += 150
    day = _day(p, q)
    pairs = {
        arm: sorted(zip(r["start"], r["end"], strict=True))
        for arm in ("p_1hz", "pq_1hz")
        for r in [detect(*arm_signal(day, arm), dp_min=30, settle=2, tol=0.3)]
    }
    assert pairs["pq_1hz"] == [(1000, 3000), (2000, 2500)]
    assert pairs["p_1hz"] == [(1000, 2500), (2000, 3000)]


def _runs(rows):
    return pd.DataFrame(rows, columns=["start", "end", "dp", "dq"])


def test_a_whole_day_run_is_not_attributed_but_a_matching_cycle_is():
    fridge = np.zeros(DAY)
    for start in range(0, DAY, 3600):
        fridge[start : start + 1000] = 100  # 28 % duty
    plugs, valid = fridge[:, None], np.ones(DAY, dtype=bool)
    runs = _runs([(0, DAY, 100, 0), (3600, 4600, 100, 0), (7200, 8200, 1000, 0)])
    assert attribute(runs, plugs, valid).tolist() == [-1, 0, -1]


def test_coverage_is_one_when_runs_match_the_plug_exactly():
    fridge = np.zeros(10_000)
    fridge[100:400] = fridge[5000:5600] = 80
    runs = _runs([(100, 400, 80, 0), (5000, 5600, 80, 0), (7000, 7100, 80, 0)])
    plugs, valid = fridge[:, None], np.ones(10_000, dtype=bool)
    labels = attribute(runs, plugs, valid)
    assert labels.tolist() == [0, 0, -1]
    assert coverage(runs, labels, 0, plugs, valid) == 1
    assert coverage(runs[:1], labels[:1], 0, plugs, valid) == pytest.approx(240 / 720)


def test_link_precision_at_half_recall_matches_a_hand_count():
    # X-X distances: 0, ln1.1/0.1 twice -> half recall needs 0.953, which admits 6 negatives
    runs = _runs([(0, 100, dp, 0) for dp in (100, 100, 110, 100, 300, 105)])
    labels = np.array([0, 0, 0, 1, -1, -1])
    assert link_precision(runs, labels, 0, use_q=False) == pytest.approx(3 / 9)
    assert link_precision(runs, np.array([0, -1, -1, 1, -1, -1]), 0, use_q=False) is None


def test_shift_control_rotates_only_valid_seconds():
    plugs = np.arange(6.0)[:, None]
    valid = np.array([True, True, False, True, True, True])
    assert shift_control(plugs, valid, 1)[:, 0].tolist() == [5, 0, 2, 1, 3, 4]


@pytest.mark.parametrize(
    ("n_pass", "n", "action"),
    [(7, 11, "GO"), (6, 11, "E0b"), (5, 11, "E0b"), (4, 11, "STOP"), (6, 9, "GO"), (4, 9, "E0b")]
    + [(3, 9, "STOP")],
)
def test_decide_scales_the_thresholds_with_the_pair_count(n_pass, n, action):
    assert decide(n_pass, n)["action"].startswith(action)


def test_q_gate_needs_a_gain_without_a_loss():
    p = {"median_coverage": 0.5, "median_precision": 0.8}
    assert q_gate({"median_coverage": 0.56, "median_precision": 0.79}, p)
    assert not q_gate({"median_coverage": 0.56, "median_precision": 0.77}, p)
    assert not q_gate({"median_coverage": 0.54, "median_precision": 0.84}, p)


def test_manifest_without_the_home_is_a_value_error_not_stop_iteration(tmp_path):
    root = _zip(tmp_path, 2, {"02/x": b"x"})
    (tmp_path / "manifest.json").write_text("[]")
    with pytest.raises(ValueError, match="manifest"):
        open_home(root, 2)


@pytest.mark.parametrize(
    ("lags", "expected"), [([-1, -2], -2), ([1, 2], 2), ([0, 1], 1), ([3, 1, 2], 2), ([], 0)]
)
def test_median_lag_rounds_half_away_from_zero(lags, expected):
    assert median_lag(lags) == expected


def test_missing_q_stops_the_run_before_any_arm_is_summarised():
    require_q({"q_present": True})
    with pytest.raises(SystemExit, match="Q"):
        require_q({"q_present": False})


def _cfg(coverage, precision):
    return {"median_coverage": coverage, "median_precision": precision}


def test_q_alternatives_show_the_verdict_depends_on_config_selection():
    pq = [_cfg(0.49, 0.06), _cfg(0.46, 0.095)]
    p = [_cfg(0.50, 0.04), _cfg(0.45, 0.04)]
    alt = q_alternatives(pq, p, selected=1, pq_valid=[0, 0], p_valid=[0, 0])
    assert alt["voided_excluded"] == {"pq": 0, "p": 0, "tie": True, "pass": False}
    assert alt["same_config"] == {"index": 1, "pass": True, "n_shared_pass": 1}


def test_open_home_takes_an_opener_and_still_gates_locked_homes_by_default(tmp_path):
    marker = object()
    assert open_home(tmp_path, 1, opener=lambda _root, _house: marker) is marker
    with pytest.raises(PermissionError):
        open_home(tmp_path, 1)


def test_load_home_passes_the_opener_through(tmp_path):
    class StopError(Exception):
        pass

    def stop(_root, _house):
        raise StopError

    with pytest.raises(StopError):
        load_home(tmp_path, 1, opener=stop)
    with pytest.raises(PermissionError):
        load_home(tmp_path, 1)
