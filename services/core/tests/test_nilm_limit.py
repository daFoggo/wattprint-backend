import json
import pickle
import sys
import zipfile

import numpy as np
import pandas as pd
import pytest

from scripts import nilm_limit as lim
from scripts.nilm_limit import (
    ARMS,
    DAY,
    DEV_HOMES,
    LOCK_FILES,
    LOCKED_ALLOWED,
    SHIFT_S,
    LockError,
    ability,
    arm_configs,
    boot_ci,
    cfg_key,
    check_summary,
    class_summary,
    config_table,
    detect_home,
    draft_lock,
    edges,
    features,
    fill_holes,
    gate,
    holm,
    ident_home,
    ident_pair,
    iso_gap,
    isolated,
    knn_scores,
    load_cache,
    load_lock,
    lock_constants,
    locked_opener,
    lodo_scores,
    match,
    match_flags,
    n90,
    n_gate,
    near_valid,
    on_segments,
    one_hz_layer,
    open_dev,
    paired,
    primary_gates,
    repair_dropouts,
    run,
    segment_events,
    select_configs,
    selected_metrics,
    sha256,
    shift_times,
    slot_mean,
    step_snr,
    theta_x,
    tpr_curve,
    transient_features,
    v0,
)
from scripts.nilm_limit_audit import day_runs, neighbour_share, plug_stats, runs_per_true


def _square(n, start, end, level, dt=1.0):
    x = np.zeros(n)
    x[int(start / dt) : int(end / dt)] = level
    return x


@pytest.mark.parametrize("house", [0, 1, 5, 7, 20, 21])
def test_locked_homes_raise_before_any_path_is_built(tmp_path, house):
    assert house not in DEV_HOMES
    with pytest.raises(PermissionError):
        open_dev(tmp_path / "missing", house)


@pytest.mark.parametrize(("dt", "settle"), [(1.0, 2), (1.0, 5), (1 / 15, 2), (15.0, 2)])
def test_square_wave_gives_one_up_and_one_down_at_the_right_time(dt, settle):
    n = int(2000 / dt)
    got = edges(_square(n, 600, 1200, 100.0, dt), dt, 15, settle)
    assert got["dp"].round().tolist() == [100, -100]
    assert got["t"].to_numpy() == pytest.approx([600, 1200], abs=max(dt, 0.1))


def test_edges_carry_dq_for_a_p_q_signal():
    p, q = _square(2000, 600, 1200, 100.0), _square(2000, 600, 1200, 40.0)
    got = edges(np.column_stack([p, q]), 1.0, 15, 2)
    assert got["dq"].round().tolist() == [40, -40]


def test_theta_is_a_fifth_of_p95_on_power_with_a_15_w_floor():
    assert theta_x(np.r_[np.zeros(100), np.full(100, 500.0)]) == pytest.approx(100.0)
    assert theta_x(np.r_[np.zeros(100), np.full(100, 20.0), [np.nan] * 5]) == 15.0
    assert theta_x(np.zeros(10)) == 15.0


def test_match_is_one_to_one_by_time_distance_with_sign_and_amplitude_rules():
    det_t, det_dp = np.array([100.0, 200.0, 300.0, 400.0]), np.array([50.0, 50.0, -50.0, 50.0])
    true_t = np.array([101.0, 102.0, 201.0, 301.0, 405.0])
    true_dp = np.array([50.0, 50.0, 50.0, 50.0, 50.0])  # 301: sign differs; 405: too far
    got = match(true_t, true_dp, det_t, det_dp, tau=2.0)
    assert got.tolist() == [0, -1, 1, -1, -1]  # two loads share one edge: only the nearer wins
    assert match(true_t, true_dp, det_t, det_dp, tau=10.0)[4] == 3  # tau decides
    assert match(np.array([100.0]), np.array([100.0]), det_t, det_dp, 2.0).tolist() == [-1]
    assert match(np.array([100.0]), np.array([64.0]), det_t, det_dp, 2.0).tolist() == [0]  # 36+10


def test_match_handles_empty_inputs():
    assert match(np.array([]), np.array([]), np.array([1.0]), np.array([1.0]), 2.0).tolist() == []
    assert match(np.array([1.0]), np.array([1.0]), np.array([]), np.array([]), 2.0).tolist() == [-1]


def test_shift_rotates_over_valid_seconds_only():
    valid = np.ones(1000, dtype=bool)
    assert shift_times(np.array([950.5]), valid, 100) == pytest.approx([50.5])
    gap = np.r_[np.ones(10), np.zeros(5), np.ones(10)].astype(bool)
    assert shift_times(np.array([8.0]), gap, 3) == pytest.approx([16.0])  # rank 11 sits at 16
    assert shift_times(np.array([23.0]), gap, 3) == pytest.approx([1.0])  # wraps over 20 valid


def test_shifted_events_of_a_periodic_load_do_not_match_a_flat_total():
    n = 20_000
    plug = np.zeros(n)
    for s in range(1000, n - 1000, 1200):
        plug[s : s + 300] = 100.0
    truth = edges(plug, 1.0, 15, 3)
    total = plug + np.random.default_rng(0).normal(0, 1, n)
    det = edges(total, 1.0, 15, 2)
    flags = match_flags(truth, det, 2.0)
    shifted = match_flags(truth, det, 2.0, valid=np.ones(n, dtype=bool), shift=997)
    assert flags.mean() == 1.0
    assert shifted.mean() <= 0.05


def test_isolation_ignores_the_events_own_edge_only():
    ref_t, ref_sign = np.array([100.0, 105.0, 300.0]), np.array([1, -1, 1])
    got = isolated(np.array([100.0, 300.0]), np.array([1, 1]), ref_t, ref_sign)
    assert got.tolist() == [False, True]


def test_step_snr_is_step_over_std_of_the_previous_minute_of_differences():
    p = 100 + (-1.0) ** np.arange(400)  # differences are +-2: std 2
    assert step_snr(np.array([50.0]), np.array([200.0]), p) == pytest.approx([25.0])
    assert np.isnan(step_snr(np.array([50.0]), np.array([3.0]), p)[0])


def _step15(spike=0.0, spike_len=8, ring=False):
    p = np.zeros(15 * 30)
    p[15 * 10 :] = 100.0
    p[15 * 10 : 15 * 10 + spike_len] = 100.0 + spike
    if ring:
        p[15 * 10 :] += 40.0 * (-1.0) ** np.arange(len(p) - 15 * 10)
    return p


def test_transient_features_overshoot_and_settling_time():
    i = np.array([15 * 10])
    flat = transient_features(_step15(), i)
    assert flat[0][0] == pytest.approx(0.0) and flat[0][1] == pytest.approx(0.0)
    spike = transient_features(_step15(spike=50.0), i)
    assert spike[0][0] == pytest.approx(0.5) and spike[0][1] == pytest.approx(8 / 15)
    assert transient_features(_step15(ring=True), i)[0][1] == pytest.approx(5.0)
    down = transient_features(100.0 - _step15(), i)  # falling edge: same shape, mirrored
    assert down[0][0] == pytest.approx(0.0)


def test_overshoot_ratio_is_capped_for_a_tiny_step():
    p = np.zeros(15 * 30)
    p[15 * 10 : 15 * 10 + 5] = 500.0  # 500 W spike on a 1 W step
    p[15 * 10 + 5 :] = 1.0
    assert transient_features(p, np.array([15 * 10]))[0][0] == 5.0


def test_transient_features_are_nan_when_the_window_leaves_the_day():
    got = transient_features(_step15(), np.array([10, 15 * 29]))
    assert np.isnan(got).all()


def _two_classes(rng, days=5, per_day=40):
    n = days * per_day
    day = np.repeat(np.arange(days), per_day)
    y = np.r_[np.ones(n, bool), np.zeros(n, bool)]
    dp = 100 + rng.normal(0, 2, 2 * n)
    dq = np.where(y, 0.0, 200.0) + rng.normal(0, 5, 2 * n)
    return dp, dq, y, np.r_[day, day]


def test_same_p_different_q_is_separable_with_q_only():
    dp, dq, y, day = _two_classes(np.random.default_rng(0))
    hard = np.ones(len(y), dtype=bool)
    for arm, low, high in (("p_1hz", 0.35, 0.65), ("pq_1hz", 0.99, 1.0)):
        x = features(dp, dq, arm)
        got = ability(lodo_scores(x, y, day), y, hard)
        assert low <= got["auc_all"] <= high
    assert got["tpr_all"] > 0.9


def test_pq_15hz_features_add_two_normalised_transient_columns():
    trans = np.array([[0.5, 1.0], [0.0, 2.0]])
    scale = np.array([0.5, 2.0])
    x = features(np.array([100.0, 50.0]), np.array([0.0, 10.0]), "pq_15hz", trans, scale)
    assert x.shape == (2, 4)
    assert x[:, 2:].tolist() == [[1.0, 0.5], [0.0, 1.0]]


def test_knn_scores_need_both_classes():
    x = np.array([[0.0], [1.0]])
    assert np.isnan(knn_scores(x, np.array([True, True]), x)).all()


def test_ability_reports_none_without_positives_or_negatives():
    got = ability(np.array([0.9, 0.8]), np.array([True, True]), np.array([False, False]))
    assert got["auc_all"] is None and got["tpr_hard"] is None
    ok = ability(np.array([0.9, 0.1]), np.array([True, False]), np.array([True, True]))
    assert ok["auc_all"] == 1.0 and ok["auc_hard"] == 1.0 and ok["n_pos"] == 1


def test_event_count_curve_marks_unreachable_n_and_n90_reads_the_plateau():
    rng = np.random.default_rng(1)
    dp, dq, y, day = _two_classes(rng, days=6, per_day=20)
    t = day * DAY + np.arange(len(y)) % 20 + (~y) * 0.5
    x = features(dp, dq, "pq_1hz")
    curve = tpr_curve(x, y, day, t, np.ones(len(y), dtype=bool), grid=(5, 10, 40, 120))
    assert curve[5] is not None and curve[10] is not None
    assert curve[40] is not None
    assert curve[120] is None  # all 120 positives are needed: no day left to test
    assert n90({5: 0.2, 10: 0.5, 20: 0.9, 40: 0.95, 80: 1.0}) == 20
    assert n90({5: None, 10: None}) is None


def test_segments_split_at_day_edges_and_pair_with_nearest_edges():
    p = np.zeros(2 * DAY)
    p[100:400] = 50.0
    p[DAY - 100 : DAY + 100] = 50.0  # runs over the day boundary: two segments
    start, end = on_segments(p, 15.0)
    assert start.tolist() == [100, DAY - 100, DAY] and end.tolist() == [400, DAY, DAY + 100]
    t = np.array([100.0, 401.0, 9999.0])
    direction = np.array([1, -1, -1])
    iu, idn = segment_events(np.array([100, 5000]), np.array([400, 6000]), t, direction, tol=3)
    assert iu.tolist() == [0, -1] and idn.tolist() == [1, -1]


def test_bootstrap_of_one_repeated_home_has_zero_width():
    got = boot_ci({"a": [0.2, 0.4, 0.6]}, n=200)
    assert got["lo"] == got["hi"] == got["median"] == 0.4


def test_bootstrap_is_seeded_and_resamples_homes():
    homes = {"a": [0.0, 0.0], "b": [1.0, 1.0], "c": [0.5]}
    first, second = boot_ci(homes, n=500), boot_ci(homes, n=500)
    assert first == second
    assert first["lo"] < first["hi"]


def test_audit_counts_detector_runs_inside_each_true_run():
    true = np.array([[100, 700], [2000, 2100]])
    starts = np.array([100, 220, 340, 460, 580, 640, 900, 2050])  # 6 in the first run
    assert runs_per_true(true, starts).tolist() == [6, 1]


def test_audit_fragmentation_of_a_synthetic_fridge_is_known_in_advance():
    p = np.zeros(DAY)
    for s in range(1000, 80_000, 1000):  # 79 cycles of 300 s ON, 700 s OFF
        p[s : s + 300] = 100.0
    runs = day_runs(p)
    assert len(runs) == 79
    # a detector that splits every cycle into 3 runs reports 3 per true run
    starts = np.repeat(runs[:, 0], 3) + np.tile([0, 100, 200], len(runs))
    assert runs_per_true(runs, starts).tolist() == [3] * 79
    stats = plug_stats(p, np.ones(DAY, dtype=bool))
    assert stats["duty"] == pytest.approx(79 * 300 / DAY) and stats["on_median_w"] == 100.0


def test_audit_neighbour_share():
    assert neighbour_share(np.array([100.0, 500.0]), np.array([105.0, 900.0])) == 0.5
    assert neighbour_share(np.array([]), np.array([1.0])) is None


def _home(days=2, seed=0):
    rng = np.random.default_rng(seed)
    n = days * DAY
    fridge = np.zeros(n)
    for s in range(1000, n - 1000, 1200):
        fridge[s : s + 300] = 100.0
    other = np.zeros(n)  # a second, unplugged load: random on/off steps
    t = 500
    while t < n - 5000:
        other[t : t + int(rng.integers(300, 3000))] = rng.choice([250.0, 600.0])
        t += int(rng.integers(3000, 9000))
    p = fridge + other + rng.normal(0, 1, n)
    return {
        "p": p,
        "q": 0.4 * p,
        "valid": np.ones(n, dtype=bool),
        "plug_p": fridge[:, None],
        "plugs": ["fridge"],
    }


def test_one_hz_layer_finds_every_periodic_event_and_balances_up_and_down():
    c = one_hz_layer(_home())
    truth = c["truth"]["fridge"]
    assert (truth["dp"] > 0).sum() == (truth["dp"] < 0).sum() > 100
    assert c["check"]["fridge"]["balanced"]
    assert c["theta"]["fridge"] == pytest.approx(20.0)
    seg = c["segments"]["fridge"]
    # a cycle runs over the day boundary: two segments, one missing its up or its down edge
    assert len(seg) == (truth["dp"] > 0).sum() + 1
    assert (seg["iu"] >= 0).sum() == len(seg) - 1 and (seg["id"] >= 0).sum() == len(seg) - 1
    for key in (("pq_1hz", 2), ("pq_1hz", 5), ("p_15s", 2)):
        assert len(c["edges"][key]) > 0
    detected = match_flags(truth, c["edges"]["pq_1hz", 2], 2.0)
    shifted = match_flags(truth, c["edges"]["pq_1hz", 2], 2.0, c["valid"], SHIFT_S)
    assert detected.mean() > 0.95
    assert shifted.mean() <= 0.05  # V0 on a total that really contains the plug


def test_detect_home_scores_a_total_that_contains_the_plug_and_the_control_near_zero():
    c = one_hz_layer(_home())
    c["dates"] = [f"d{k}" for k in range(10)]  # eligibility needs >= 7 valid days
    for s in (1, 2, 5):  # no 15 Hz data here: reuse the 1 Hz edges for the fourth arm
        c["edges"]["pq_15hz", s] = c["edges"]["pq_1hz", s]
    rows = {2: detect_home(c)}
    table = config_table(rows)
    selected = select_configs(table)
    row = table["pq_1hz"][selected["pq_1hz"]]["pairs"]["02/fridge"]
    assert row["eligible"] and row["R"] > 0.95 and row["Rs"] <= 0.05
    assert row["M1_up"] > 0.9 and row["M1_down"] > 0.9
    assert rows[2]["m1b"]["pq_1hz"][selected["pq_1hz"]]["precision"] > 0.2
    got = selected_metrics(c, {"pq_1hz": selected["pq_1hz"]})["pq_1hz"]
    assert got["m5"]["fridge"]["M5"] > 0.95 and got["m5"]["fridge"]["M5s"] <= 0.05
    assert sum(g[0] for g in got["m2"]["fridge"].values()) == row["n_up"] + row["n_down"]


def _sample(rng, days, q_gap):
    dp, dq, y, day = _two_classes(rng, days=days, per_day=40)
    dq = dq - (200.0 - q_gap) * ~y  # q_gap = 0: classes share Q as well as P
    return {
        "dp": dp, "dq": dq, "trans": None, "y": y, "day": day,
        "t": day * DAY + np.arange(len(y)) % 40 + 0.5 * ~y,
        "hard": np.ones(len(y), dtype=bool), "n_true_up": int(y.sum()), "days": days,
    }  # fmt: skip


def test_ident_pair_q_makes_classes_separable_p_alone_does_not_and_m4_needs_14_days():
    rng = np.random.default_rng(3)
    s = _sample(rng, 16, q_gap=200.0)
    p_only, with_q = ident_pair("p_1hz", s, None), ident_pair("pq_1hz", s, None)
    assert p_only["m3"]["auc_hard"] < 0.65 and with_q["m3"]["auc_hard"] > 0.99
    assert (
        with_q["m4"]["n90"] == 5 and with_q["m4"]["n_max"] == 80
    )  # separable from the first events
    short = ident_pair("pq_1hz", _sample(rng, 10, 200.0), None)
    assert short["m3"] is not None and short["m4"] is None  # M4 needs 14 days
    rare = _sample(rng, 16, 200.0)
    rare["y"] = rare["y"] & (np.arange(len(rare["y"])) < 5)
    assert ident_pair("pq_1hz", rare, None)["m3"] is None  # fewer than 10 matched events


def test_15_s_reading_is_the_mean_of_the_valid_seconds_when_at_least_eight_are_valid():
    p = np.tile(np.arange(15.0), 3)
    p[[0, 1]] = np.nan  # 13 valid: mean of 2..14
    p[15:23] = np.nan  # 7 valid: no reading
    p[30:40] = np.nan  # 5 valid: no reading
    got = slot_mean(p)
    assert got[0] == pytest.approx(8.0) and np.isnan(got[1]) and np.isnan(got[2])


def test_events_beside_a_hole_in_the_total_are_undefined():
    valid = np.ones(100, dtype=bool)
    valid[50] = False
    got = near_valid(np.array([10.0, 46.0, 45.0, 54.0, 55.0]), valid)
    assert got.tolist() == [True, False, True, False, True]


def test_bridge_fills_a_hole_only_between_two_samples_above_the_floor():
    p = np.full(100, 100.0)
    p[10:30] = np.nan  # 20 s, both sides ON: bridged
    p[50:60] = np.nan
    p[60:] = 5.0  # right side below the floor: left as a hole
    fixed = fill_holes(p, 30, floor=40.0)
    assert (fixed[10:30] == 100.0).all() and np.isnan(fixed[50:60]).all()
    assert np.isnan(fill_holes(p, 5)[10:30]).all()  # the default gap limit is short


def test_meter_dropouts_inside_one_level_are_filled_but_real_gaps_are_not():
    p = np.full(300, 113.0)
    p[10:12] = 0.0  # 2 s dropout, same level on both sides
    p[50:60] = 0.0  # 10 s: a real stop, longer than 5 s
    p[100:102] = 0.0
    p[102:] = 60.0  # 2 s gap between two different levels: a real step, not repaired
    p[200:203] = np.nan  # a short hole inside one level is filled, but it is not an OFF gap
    p[250:260] = np.nan  # a long hole is left alone
    fixed, n = repair_dropouts(p)
    assert n == 1 and (fixed[10:12] == 113.0).all()
    assert (fixed[50:60] == 0).all() and (fixed[100:102] == 0).all()
    assert (fixed[200:203] == 60.0).all() and np.isnan(fixed[250:260]).all()
    flat, count = repair_dropouts(np.r_[np.zeros(5), np.full(5, 100.0), [0.0], np.full(5, 100.0)])
    assert count == 1 and flat[10] == 100.0  # a leading OFF run has no level before it: untouched
    assert (flat[:5] == 0).all()


def test_holm_adjusts_the_smallest_p_by_the_number_of_tests_and_stays_monotone():
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert holm([0.5]) == [0.5]


def test_gate_needs_a_median_over_the_floor_and_a_ci_above_zero():
    clear = gate({"a": [0.3, 0.4], "b": [0.35, 0.45]}, 0.1)
    assert clear["pass"] and clear["n_pairs"] == 4 and clear["width"] >= 0
    assert not gate({"a": [0.05, 0.06]}, 0.1)["pass"]  # positive but under the floor
    assert not gate({"a": [-0.2, 0.3], "b": [-0.3, 0.2]}, 0.0)["pass"]  # the CI reaches below 0


def test_paired_differences_skip_pairs_missing_in_either_arm():
    table = {
        "x": {"02/fridge": {"v": 0.9}, "02/tv": {"v": 0.5}, "06/fridge": {"v": None}},
        "y": {"02/fridge": {"v": 0.4}, "06/fridge": {"v": 0.1}},
    }
    assert paired(table, "x", "y", "v") == {"02": [pytest.approx(0.5)]}


def test_isolation_gap_needs_five_events_in_each_group():
    pair = {"eligible": True}
    groups = {"iso_ge10": [10, 9, 1], "busy_ge10": [10, 5, 1], "busy_lt3": [4, 0, 0]}
    x3 = {"pairs": {"q": {"02/fridge": pair}}, "m2": {"q": {"02/fridge": groups}}}
    assert iso_gap(x3, "q")["02"] == [pytest.approx((8 / 10) - (4 / 14))]
    groups["busy_lt3"] = [0, 0, 0]
    groups["busy_ge10"] = [4, 4, 0]
    assert iso_gap(x3, "q") == {}


def test_c6_reads_m5_as_the_share_of_the_ceiling_not_the_raw_share():
    # raw M5 0.30 is under 0.60, but 0.30 / ceiling 0.35 = 0.86 passes; no ceiling: skipped
    def row(m5, ceiling):
        return {
            "M1": 0.7, "tpr_hard": 0.6, "M5": m5, "M5_ceiling": ceiling, "m4": None, "days": 20,
        }  # fmt: skip

    fridge = {"02/fridge": row(0.30, 0.35), "11/fridge": row(0.0, 0.0), "15/fridge": row(0.3, 0.4)}
    tv = {"02/tv": row(0.10, 0.35), "11/tv": row(0.1, 0.4)}
    out = class_summary({"pq_1hz": {**fridge, **tv}}, "pq_1hz")
    assert out["fridge"]["c6"]
    assert not out["tv"]["c6"]


def test_n90_is_read_against_n_80_and_is_not_evaluable_without_it():
    # the curve stops at n = 20: 90 % of the value at n = 20 is not 90 % of the value at n = 80
    assert n90({5: 0.2, 10: 0.5, 20: None, 40: None, 80: None}) is None
    assert n90({5: 0.9, 10: 0.9, 20: 0.9, 40: None, 80: None}) is None
    assert n90({5: 0.27, 10: 0.3, 20: 0.4, 40: 0.55, 80: 0.6}) == 40
    assert n90({5: 0.9, 10: 0.0, 20: 0.1, 40: None, 80: 1.0}) == 5  # n = 80 is the reference


def test_ident_pair_with_fewer_than_80_feasible_events_has_no_n90_but_keeps_n_max():
    rng = np.random.default_rng(5)
    s = _sample(rng, 16, q_gap=200.0)
    s["y"] = s["y"] & (np.arange(len(s["y"])) % 16 == 0)  # 40 positives over 16 days
    m4 = ident_pair("pq_1hz", s, None)["m4"]
    assert m4["n_max"] == 20 and m4["n90"] is None and m4["days_n90"] is None


def _m4(n90_value, n_max=80, plateau=0.5, days=3.0):
    curve = {str(n): None for n in (5, 10, 20, 40, 80)}
    curve[str(n_max)] = plateau
    return {"curve": curve, "n_max": n_max, "n90": n90_value, "days_n90": days}


def _pair(m4, days=20):
    return {
        "M1": 0.7, "tpr_hard": 0.6, "M5": 0.5, "M5_ceiling": 0.6, "m4": m4, "days": days,
    }  # fmt: skip


def _c5(rows):
    table = {"a": {f"0{i}/fridge": r for i, r in enumerate(rows)}}
    return class_summary(table, "a")["fridge"]["c5"]


def test_c5_counts_pairs_with_too_few_matches_as_not_reached():
    reached = [_pair(_m4(5)) for _ in range(3)]
    weak = [_pair(None), _pair(None)]  # 14+ days but under 10 matched events: m4 is None
    got = _c5(reached + weak)
    assert got == {"n_pairs": 5, "n_ok": 3, "pass": False}  # 3 of 5, not 3 of 3
    assert _c5(reached + [_pair(None, days=10)])["pass"]  # a short home is not eligible for M4


def test_c5_does_not_count_n90_that_was_read_below_n_80_or_a_flat_curve():
    short = _pair(_m4(None, n_max=20))  # n_max 20: n90 not evaluable
    flat = _pair(_m4(5, plateau=0.05))  # chance level
    slow = _pair(_m4(80, days=30.0))  # too many days
    got = _c5([short, flat, slow, _pair(_m4(5))])
    assert got["n_ok"] == 1 and not got["pass"]


def test_c6_counts_an_unevaluable_m3_as_zero_and_lists_it():
    rows = {f"0{i}/fridge": _pair(None) for i in range(3)}
    rows["01/fridge"] = _pair(None) | {"tpr_hard": None}
    rows["02/fridge"] = _pair(None) | {"tpr_hard": None}
    out = class_summary({"a": rows}, "a")["fridge"]
    assert out["M3"] == 0.0 and not out["c6"]  # median of 0, 0, 0.6 is 0, not 0.6
    assert out["m3_missing"] == ["01/fridge", "02/fridge"]


@pytest.mark.parametrize(
    ("field", "value"), [("M1", 0.59), ("tpr_hard", 0.49), ("M5", 0.47)]
)  # M5 / ceiling 0.6 = 0.78 < 0.80
def test_c6_fails_when_any_one_of_the_three_medians_is_under_its_floor(field, value):
    good = {"02/fridge": _pair(None) | {"M5": 0.5}}  # 0.5 / 0.6 = 0.83
    assert class_summary({"a": good}, "a")["fridge"]["c6"]
    bad = {"02/fridge": _pair(None) | {"M5": 0.5} | {field: value}}
    assert not class_summary({"a": bad}, "a")["fridge"]["c6"]


def test_n_gate_needs_three_classes():
    assert not n_gate(["a", "b"])["pass"] and n_gate(["a", "b", "c"])["pass"]


def _ci(p, median=0.3, lo=0.1):
    return {"median": median, "lo": lo, "hi": 0.5, "p": p}


def test_a_raw_p_of_004_over_three_tests_does_not_pass_the_primary_gates(monkeypatch):
    per_home = {k: {"a": [0.3]} for k in ("C1", "C2", "C3")}
    monkeypatch.setattr(lim, "boot_ci", lambda _v, **_k: _ci(0.04))
    got = primary_gates(per_home)
    assert all(not g["pass"] and g["holm_p"] == pytest.approx(0.12) for g in got.values())
    monkeypatch.setattr(lim, "boot_ci", lambda _v, **_k: _ci(0.01))
    assert all(g["pass"] for g in primary_gates(per_home).values())  # Holm 0.03


def test_primary_gate_still_needs_the_floor_and_a_ci_above_zero_with_a_small_p(monkeypatch):
    per_home = {k: {"a": [0.3]} for k in ("C1", "C2", "C3")}
    monkeypatch.setattr(lim, "boot_ci", lambda _v, **_k: _ci(0.0, median=0.04))  # under every floor
    assert not any(g["pass"] for g in primary_gates(per_home).values())
    monkeypatch.setattr(lim, "boot_ci", lambda _v, **_k: _ci(0.0, lo=-0.01))
    assert not any(g["pass"] for g in primary_gates(per_home).values())


def _cfg(m1, rs, m5s):
    return {"median_M1": m1, "median_Rs": rs, "median_M5s": m5s}


def test_selection_skips_configs_that_fail_v0_or_cannot_be_checked():
    table = {
        "a": {
            "leaky": _cfg(0.9, 0.06, 0.0),  # best M1 but R_shift over 0.05
            "m5_leaky": _cfg(0.85, 0.01, 0.08),  # shifted M5 over 0.05
            "no_rs": _cfg(0.8, None, 0.0),  # unknown is not a pass
            "no_m5s": _cfg(0.8, 0.0, None),
            "ok": _cfg(0.5, 0.04, 0.0),
            "ok_lower": _cfg(0.4, 0.0, 0.0),
        }
    }
    assert select_configs(table) == {"a": "ok"}
    none_pass = {"a": {"x": _cfg(0.5, 0.2, 0.0), "y": _cfg(0.7, 0.3, 0.0)}}
    assert select_configs(none_pass) == {"a": "y"}  # no config passes: highest M1 overall


def test_v0_needs_both_shifted_recall_and_shifted_m5_under_the_limit():
    def run_v0(rs, m5s):
        pairs = {f"0{i}/fridge": {"eligible": True, "Rs": rs} for i in range(3)}
        pairs["09/tv"] = {"eligible": False, "Rs": 0.9}  # not eligible: ignored
        table = {"a": {"k": {"pairs": pairs}}}
        m5 = {"a": {key: {"M5s": m5s} for key in pairs}}
        return v0(table, {"a": "k"}, m5)["a"]

    assert run_v0(0.04, 0.0)["valid"]
    assert not run_v0(0.06, 0.0)["valid"] and not run_v0(0.04, 0.06)["valid"]
    assert not run_v0(None, 0.0)["valid"]


def _ident_case(undefined_near):
    n = 25
    t = 1000.0 + 700.0 * np.arange(n)
    truth = pd.DataFrame({"t": t, "dp": np.full(n, 100.0), "day": 0})
    t_other = 90_000.0 + 700.0 * np.arange(10)  # unrelated up edges of the same size
    t_und = 300_000.0 + 700.0 * np.arange(5)  # X's own events next to a hole in the total
    det_t = np.r_[t, t_other, t_und]
    det = pd.DataFrame(
        {"t": det_t, "dp": 100.0, "dq": 0.0, "day": (det_t // DAY).astype(int)}
    ).sort_values("t", ignore_index=True)
    und = pd.DataFrame({"t": t_und if undefined_near else [], "dp": 100.0, "day": 0})
    return {
        "edges": {("pq_1hz", 2): det},
        "truth": {"x": truth},
        "undefined": {"x": und},
        "check": {"x": {"up": n}},
        "dates": list(range(10)),
    }


def test_x_edges_matched_to_undefined_events_leave_the_negatives():
    kept = ident_home(_ident_case(True), {"pq_1hz": "s2_d10"})["samples"]["pq_1hz"]["x"]
    assert kept["y"].sum() == 25 and len(kept["y"]) == 25 + 10  # 5 own-size edges dropped
    assert kept["hard"].sum() == 10
    # without the fix (the events are not known) the same edges would be hard negatives
    leaked = ident_home(_ident_case(False), {"pq_1hz": "s2_d10"})["samples"]["pq_1hz"]["x"]
    assert len(leaked["y"]) == 25 + 10 + 5 and leaked["hard"].sum() == 15


def test_one_hz_layer_keeps_the_undefined_events_it_removes_from_truth():
    c = _home()
    c["valid"][20_199:20_202] = False  # the fridge starts at 20_200
    c["p"][20_199:20_202] = np.nan
    c = one_hz_layer(c)
    assert c["undefined_events"] == len(c["undefined"]["fridge"]) > 0
    assert set(c["undefined"]["fridge"].columns) >= {"t", "dp"}
    # running the layer again on the same dict (from-cache refresh) does not double-count
    again = one_hz_layer(c)
    assert again["undefined_events"] == len(again["undefined"]["fridge"])


# --- lock path ---


def _lock_repo(tmp_path):
    repo = tmp_path / "repo"
    for rel in LOCK_FILES:
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(f"content of {rel}")
    return repo


def _lock(repo, **over):
    lock = {
        "signed": True,
        "signer": "the user",
        "date": "2026-12-03",
        "hashes": {rel: sha256(repo / rel) for rel in LOCK_FILES},
        "locked_homes": list(LOCKED_ALLOWED),
        "detector_config_per_arm": {a: cfg_key(*arm_configs(a)[0]) for a in ARMS},
        "norm_15hz": {"overshoot_std": 2.0, "settle_std": 1.0},
        "constants": json.loads(json.dumps(lock_constants())),
    } | over
    path = repo / "lock.json"
    path.write_text(json.dumps(lock))
    return path


def test_a_signed_lock_with_matching_hashes_loads():
    assert len(LOCKED_ALLOWED) == 15 and not set(LOCKED_ALLOWED) & {0, 5, *DEV_HOMES}


def test_signed_lock_loads_and_gives_homes_configs_and_norm(tmp_path):
    repo = _lock_repo(tmp_path)
    lock = load_lock(_lock(repo), repo)
    assert lock["locked_homes"] == list(LOCKED_ALLOWED)
    assert set(lock["detector_config_per_arm"]) == set(ARMS)


@pytest.mark.parametrize(
    "over",
    [
        {"signed": False},
        {"signed": "yes"},
        {"signed": None},
        {"signer": ""},
        {"signer": None},
        {"date": None},
        {"locked_homes": [1, 2]},
        {"locked_homes": [5]},
        {"locked_homes": [0, 1]},
        {"locked_homes": [99]},
        {"locked_homes": []},
        {"locked_homes": [1, 1]},
        {"detector_config_per_arm": {a: "s9_d99" for a in ARMS}},
        {"detector_config_per_arm": {"p_15s": "s2_d10"}},
        {"norm_15hz": {"overshoot_std": 0.0, "settle_std": 1.0}},
        {"norm_15hz": None},
        {"constants": {"MIN_DAYS": 1}},
        {"hashes": {}},
    ],
)
def test_a_lock_that_is_unsigned_or_inconsistent_is_refused(tmp_path, over):
    repo = _lock_repo(tmp_path)
    with pytest.raises(LockError):
        load_lock(_lock(repo, **over), repo)


def test_a_tampered_or_missing_file_or_lock_is_refused(tmp_path):
    repo = _lock_repo(tmp_path)
    path = _lock(repo)
    for rel in LOCK_FILES:
        original = (repo / rel).read_text()
        (repo / rel).write_text(original + " ")
        with pytest.raises(LockError):
            load_lock(path, repo)
        (repo / rel).write_text(original)
    assert load_lock(path, repo)  # restored: loads again
    with pytest.raises(LockError):
        load_lock(repo / "nope.json", repo)


@pytest.mark.parametrize("stage", ["events", "detect", "ident", "report"])
@pytest.mark.parametrize("kind", ["unsigned", "tampered", "missing"])
def test_the_locked_run_raises_before_any_path_is_touched(tmp_path, monkeypatch, stage, kind):
    repo = _lock_repo(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    if kind == "unsigned":
        lock = _lock(repo, signed=False)
    elif kind == "tampered":
        lock = _lock(repo)
        (repo / LOCK_FILES[1]).write_text("edited after signing")
    else:
        lock = None
    if lock:
        (out / "lock.json").write_text(lock.read_text())

    def boom(*_a, **_k):
        raise AssertionError("a data path was touched")

    monkeypatch.setattr(lim.e0, "open_verified", boom)
    monkeypatch.setattr(lim.e0, "md5", boom)
    monkeypatch.setattr(lim, "load_cache", boom)
    root = tmp_path / "zips"  # does not exist
    for check in (False, True):
        with pytest.raises(LockError):
            run(root, out, "locked", None if check else stage, check=check, repo=repo)
    assert not (tmp_path / "limit_cache").exists() and not root.exists()


def test_the_locked_opener_only_opens_homes_in_the_signed_list(tmp_path, monkeypatch):
    monkeypatch.setattr(lim.e0, "open_verified", lambda _root, house, _manifest: f"opened {house}")
    opener = locked_opener({"locked_homes": [1, 3]})
    assert opener(tmp_path, 3) == "opened 3"
    for house in (2, 6, 0, 5, 4, 7):  # dev, used, or locked but not in this lock
        with pytest.raises(PermissionError):
            opener(tmp_path, house)
    with pytest.raises(PermissionError):  # a hand-made list cannot add a home outside the 15
        locked_opener({"locked_homes": [2, 99]})(tmp_path, 99)


def test_load_cache_follows_the_split(tmp_path):
    root = tmp_path / "enertalk" / "zips"
    cache = tmp_path / "enertalk" / "limit_cache"
    cache.mkdir(parents=True)
    (cache / "dev_02.pkl").write_bytes(pickle.dumps({"house": 2}))
    (cache / "locked_03.pkl").write_bytes(pickle.dumps({"house": 3}))
    assert load_cache(root, 2) == {"house": 2}
    assert load_cache(root, 3, {"locked_homes": [3]}) == {"house": 3}
    other = {"locked_homes": [3]}
    for house, lock in (
        (3, None),
        (1, None),
        (0, None),
        (2, other),
        (4, other),
        (5, {"locked_homes": [5]}),
    ):
        with pytest.raises(PermissionError):
            load_cache(root, house, lock)


def test_check_prints_only_valid_days_true_events_and_eligible_pairs():
    c = one_hz_layer(_home())
    c["dates"] = [f"d{k}" for k in range(10)]
    got = check_summary(c)
    assert set(got) == {"valid_days", "pairs"} and got["valid_days"] == 10
    assert set(got["pairs"]["fridge"]) == {"true_up", "true_down", "eligible"}
    assert got["pairs"]["fridge"]["true_up"] > 100 and got["pairs"]["fridge"]["eligible"]


def test_the_draft_lock_is_unsigned_and_loads_once_the_user_signs_it(tmp_path):
    repo = _lock_repo(tmp_path)
    selected = {a: cfg_key(*arm_configs(a)[0]) for a in ARMS}
    draft = draft_lock(selected, {"overshoot_std": 2.0, "settle_std": 1.0}, repo)
    assert draft["signed"] is False and draft["signer"] is None
    path = repo / "lock.json"
    path.write_text(json.dumps(draft))
    with pytest.raises(LockError):
        load_lock(path, repo)  # unsigned
    path.write_text(json.dumps(draft | {"signed": True, "signer": "user", "date": "2026-12-03"}))
    assert load_lock(path, repo)["detector_config_per_arm"] == selected


def test_the_audit_refuses_a_cache_with_a_home_outside_the_development_five(tmp_path, monkeypatch):
    from scripts import nilm_limit_audit as audit

    cache = tmp_path / "analysed.pkl"
    cache.write_bytes(pickle.dumps(({1: {}}, None, {1: {}})))
    argv = ["audit", str(cache), str(tmp_path / "r.json"), str(tmp_path / "o.json")]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(PermissionError):
        audit.main()


def test_the_locked_opener_reads_the_hashed_manifest_not_the_callers(tmp_path, monkeypatch):
    repo = _lock_repo(tmp_path)
    monkeypatch.setattr(lim, "REPO", repo)
    root = tmp_path / "data" / "zips"
    root.mkdir(parents=True)
    path = root / "enertalk-dataset-01.zip"
    with zipfile.ZipFile(path, "w") as file:
        file.writestr("01/x", b"x")
    forged = [{"name": path.name, "size": path.stat().st_size, "md5": lim.e0.md5(path)}]
    (root.parent / "manifest.json").write_text(json.dumps(forged))  # next to the caller's root
    (repo / lim.MANIFEST).write_text("[]")  # the hashed manifest does not list the zip
    with pytest.raises(ValueError, match="manifest"):
        locked_opener({"locked_homes": [1]})(root, 1)
    (repo / lim.MANIFEST).write_text(json.dumps(forged))
    locked_opener({"locked_homes": [1]})(root, 1).close()


def test_a_second_locked_events_run_needs_a_rerun_reason(tmp_path, monkeypatch):
    repo = _lock_repo(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    (out / "lock.json").write_text(_lock(repo).read_text())
    calls = []
    monkeypatch.setattr(lim, "stage_events", lambda *a, **k: calls.append(a))
    run(tmp_path, out, "locked", "events", repo=repo)
    log = json.loads((out / "locked-run-log.json").read_text())
    assert len(calls) == 1 and len(log) == 1 and log[0]["reason"] is None
    with pytest.raises(LockError, match="rerun"):
        run(tmp_path, out, "locked", "events", repo=repo)
    assert len(calls) == 1
    run(tmp_path, out, "locked", "events", repo=repo, rerun_reason="disk full at home 7")
    log = json.loads((out / "locked-run-log.json").read_text())
    assert len(calls) == 2 and log[1]["reason"] == "disk full at home 7"


def test_dump_reports_nan_inputs_as_unevaluable_instead_of_crashing(tmp_path):
    path = tmp_path / "r.json"
    lim.dump(path, {"gate": {"M1": float("nan"), "ok": 1.0}, "rows": [{"x": np.float32("nan")}]})
    got = json.loads(path.read_text())
    assert got["gate"] == {"M1": None, "ok": 1.0} and got["rows"] == [{"x": None}]
    assert got["unevaluable"] == ["gate.M1", "rows.0.x"]
    lim.dump(path, {"a": 1.0})
    assert "unevaluable" not in json.loads(path.read_text())
