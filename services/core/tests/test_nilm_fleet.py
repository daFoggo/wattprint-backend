import numpy as np
import pandas as pd
import pytest

from scripts.nilm_fleet import (
    Episode,
    adapt,
    allocate,
    classify,
    episodes,
    promotion,
    read_house,
    similar,
    train,
    truth,
)


def test_pairs_on_and_off_without_crossing_gap():
    watts = np.array([100, 100, 2100, 2100, 100, 100, 2100, 2100, np.nan, 100])
    assert [(event.start, event.end) for event in episodes(watts)] == [(2, 4)]


def test_adaptation_requires_repeated_prior_events_and_keeps_labels_distinct():
    kettle = Episode(2, 8, (2000, 2000, 6, 2000, 0))
    same = Episode(8, 14, (2010, 2005, 6, 2000, 0))
    other = Episode(14, 20, (2800, 2800, 6, 2800, 0))
    third = Episode(20, 26, (1990, 1990, 6, 2000, 0))
    profile = adapt([("Kettle", kettle, 0.8), ("Kettle", same, 0.9), ("Kettle", third, 0.9)])
    assert profile.supports("Kettle", same)
    assert not profile.supports("Kettle", other)
    assert not profile.supports("Toaster", same)
    assert not adapt([("Kettle", kettle, 0.9)]).supports("Kettle", same)


def test_overlapping_pairs_do_not_count_as_independent_observations():
    pairs = [
        ("Kettle", Episode(start, 7, (2000, 2000, 7 - start, 2000, 0)), 0.95) for start in (1, 3, 5)
    ]
    assert not adapt(pairs).supports("Kettle", pairs[1][1])


def test_abstentions_and_overlaps_leave_nonnegative_residual():
    watts = np.array([100.0, 1200.0, 1300.0, 100.0, np.nan])
    one = Episode(1, 3, (1100, 1100, 2, 1100, 0))
    two = Episode(2, 4, (1200, 1200, 2, 1200, 0))
    pred = allocate(watts, [("Kettle", one, 0.95), ("Toaster", two, 0.81)])
    np.testing.assert_array_equal(pred["Toaster"][:4], 0)
    assert pred["Other"][0] == 100
    np.testing.assert_allclose(sum(pred.values()), watts, equal_nan=True)


def test_holdout_issues_flag_does_not_remove_aggregate_samples(tmp_path):
    path = tmp_path / "CLEAN_House8.csv"
    path.write_text(
        "Unix,Aggregate,Appliance9,Appliance5,Issues\n"
        "0,100,0,0,0\n"
        "15,2100,2000,0,1\n"
        "30,2100,2000,0,0\n",
        encoding="utf-8",
    )
    held = read_house(tmp_path, 8, 1, source=False)
    source = read_house(tmp_path, 8, 1, source=True)
    assert held["Aggregate"].tolist() == [100, 2100, 2100]
    assert held["Issues"].iloc[1] == 1
    assert np.isnan(source["Aggregate"].iloc[1])


def test_truth_requires_single_in_tolerance_finite_plug_match():
    event = Episode(1, 3, (2000, 2000, 2, 2000, 0))
    assert (
        truth(
            event,
            {
                "Kettle": np.array([0.0, 2000.0, 2000.0, 0.0]),
                "Toaster": np.array([0.0, 0.0, 0.0, 0.0]),
            },
        )
        == "Kettle"
    )
    assert (
        truth(
            event,
            {
                "Kettle": np.array([0.0, 2000.0, 2000.0, 0.0]),
                "Toaster": np.array([0.0, 1900.0, 1900.0, 0.0]),
            },
        )
        == "Unknown"
    )
    assert (
        truth(
            event,
            {
                "Kettle": np.array([0.0, 1200.0, 1200.0, 0.0]),
                "Toaster": np.array([0.0, 0.0, 0.0, 0.0]),
            },
        )
        == "Unknown"
    )
    assert (
        truth(
            event,
            {
                "Kettle": np.array([0.0, np.nan, 2000.0, 0.0]),
                "Toaster": np.array([0.0, 0.0, 0.0, 0.0]),
            },
        )
        == ""
    )


def test_classify_suppresses_unknown_and_abstains_without_threshold():
    class StubModel:
        classes_ = np.array(["Kettle", "Toaster", "Unknown"])

        def predict_proba(self, _x):
            return np.array(
                [
                    [0.92, 0.05, 0.03],
                    [0.05, 0.91, 0.04],
                    [0.05, 0.05, 0.90],
                    [0.70, 0.10, 0.20],
                ]
            )

    events = [Episode(i * 4, i * 4 + 2, (2000, 2000, 2, 2000, 0)) for i in range(4)]
    assert classify(StubModel(), {"Kettle": 0.8}, []) == []
    accepted = classify(StubModel(), {"Kettle": 0.8}, events)
    assert [(label, ev.start) for label, ev, _ in accepted] == [("Kettle", 0)]
    assert classify(StubModel(), {}, events) == []


def test_promotion_requires_both_homes_active_precise_and_non_regressing():
    def stats(pos, prec, f1):
        return {"positive_bins": pos, "precision": prec, "energy_f1": f1}

    def run(k_a, k_b, t_a, t_b):
        return {
            8: {
                "adapted": {"Kettle": k_a[0], "Toaster": t_a[0]},
                "fallback": {"Kettle": k_a[1], "Toaster": t_a[1]},
            },
            19: {
                "adapted": {"Kettle": k_b[0], "Toaster": t_b[0]},
                "fallback": {"Kettle": k_b[1], "Toaster": t_b[1]},
            },
        }

    passing = promotion(
        run(
            (stats(10, 0.85, 0.65), stats(10, 0.5, 0.60)),
            (stats(10, 0.80, 0.60), stats(10, 0.5, 0.60)),
            (stats(10, 0.82, 0.45), stats(10, 0.3, 0.40)),
            (stats(10, 0.90, 0.35), stats(10, 0.3, 0.35)),
        )
    )
    assert passing["Kettle"]["passes"] and passing["Toaster"]["passes"]

    one_home_imprecise = promotion(
        run(
            (stats(10, 0.95, 0.70), stats(10, 0.5, 0.60)),
            (stats(10, 0.79, 0.70), stats(10, 0.5, 0.60)),
            (stats(0, 0.95, 0.70), stats(0, 0.3, 0.40)),
            (stats(10, 0.95, 0.70), stats(10, 0.3, 0.35)),
        )
    )
    assert not one_home_imprecise["Kettle"]["passes"]
    assert not one_home_imprecise["Toaster"]["passes"]

    f1_regressed = promotion(
        run(
            (stats(10, 0.90, 0.50), stats(10, 0.5, 0.60)),
            (stats(10, 0.90, 0.55), stats(10, 0.5, 0.60)),
            (stats(10, 0.90, 0.40), stats(10, 0.3, 0.40)),
            (stats(10, 0.90, 0.40), stats(10, 0.3, 0.40)),
        )
    )
    assert not f1_regressed["Kettle"]["passes"]
    assert f1_regressed["Toaster"]["passes"]


def test_train_returns_empty_thresholds_when_validation_has_no_episodes():
    pytest.importorskip("sklearn")

    agg = np.full(100, 100.0)
    kettle = np.zeros(100)
    toaster = np.zeros(100)
    for idx, (power, channel) in enumerate(
        [(2000.0, kettle), (900.0, toaster), (1500.0, None)] * 3
    ):
        start = 2 + idx * 8
        agg[start : start + 3] = 100.0 + power
        if channel is not None:
            channel[start : start + 3] = power

    source = pd.DataFrame({"Aggregate": agg, "Kettle": kettle, "Toaster": toaster})
    flat_val = pd.DataFrame(
        {
            "Aggregate": np.full(40, 100.0),
            "Kettle": np.zeros(40),
            "Toaster": np.zeros(40),
        }
    )
    _model, thresholds, counts = train([source], flat_val)
    assert thresholds == {}
    assert counts == {"Kettle": 3, "Toaster": 3, "Unknown": 3}


def test_similar_is_symmetric_and_does_not_lock_onto_outlier():
    normal_a = Episode(1, 7, (2000, 2000, 6, 2000, 0))
    normal_b = Episode(10, 16, (2000, 2000, 6, 2000, 0))
    outlier = Episode(20, 26, (2300, 2300, 6, 2300, 0))
    assert similar(normal_a, outlier) == similar(outlier, normal_a)
    profile = adapt(
        [("Kettle", normal_a, 0.9), ("Kettle", normal_b, 0.9), ("Kettle", outlier, 0.9)]
    )
    assert profile.recurring["Kettle"] == []
