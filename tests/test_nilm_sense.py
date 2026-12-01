import numpy as np
import pandas as pd
import pytest

from scripts import nilm_sense
from scripts.nilm_sense import (
    Cluster,
    Event,
    allocate,
    always_on,
    cluster_events,
    cluster_truth,
    extract_events,
    match_cluster,
    train_fleet,
)


def test_always_on_tracks_baseload_respects_nans_and_never_exceeds_meter():
    watts = np.full(100, 120.0)
    watts[10:20] = 2200.0
    watts[50:55] = np.nan
    watts[70] = 80.0
    base = always_on(watts, window_bins=40)
    assert np.isnan(base[50:55]).all()
    finite = np.isfinite(watts)
    assert (base[finite] >= 0).all()
    assert (base[finite] <= watts[finite]).all()
    assert base[15] <= 125.0


def test_extract_events_catches_two_bin_ramp_and_never_crosses_gap():
    # First event ramps across 2 bins (100 -> 1100 -> 2100 -> 2100 -> 1100 -> 100).
    # Second event is interrupted by a NaN gap and must be ignored.
    watts = np.array(
        [100.0, 100.0, 100.0, 1100.0, 2100.0, 2100.0, 2100.0, 1100.0, 100.0, 100.0, 100.0]
        + [2100.0, 2100.0, np.nan, 100.0, 100.0]
    )
    ts = np.arange(len(watts), dtype=np.int64) * 15
    events = extract_events(watts, ts)
    assert len(events) == 1
    assert events[0].scale == "high"
    assert 1800.0 <= events[0].watts <= 2100.0
    assert events[0].end <= 10


def test_cluster_events_separates_kettle_from_bursty_thermostat_and_night_fridge():
    # 5 isolated daytime kettle boils (~2500 W, 6 bins, 3 hours apart)
    kettle_ts = [8 * 3600 + i * 3 * 3600 for i in range(5)]
    kettle_events = [
        Event(i * 20, i * 20 + 6, t, "high", 2500.0 + i * 10, 6, 2500.0, 2500.0, 0.02)
        for i, t in enumerate(kettle_ts)
    ]
    # 5 bursty oven thermostat cycles at the EXACT SAME wattage (2500 W, 6 bins, 4 minutes apart)
    oven_ts = [18 * 3600 + i * 240 for i in range(5)]
    oven_events = [
        Event(200 + i * 16, 200 + i * 16 + 6, t, "high", 2500.0, 6, 2500.0, 2500.0, 0.02)
        for i, t in enumerate(oven_ts)
    ]
    # 6 overnight fridge cycles (~120 W, 40 bins, 1 hour apart at 00:00..05:00)
    fridge_ts = [0 * 3600 + i * 3600 for i in range(6)]
    fridge_events = [
        Event(400 + i * 80, 400 + i * 80 + 40, t, "low", 120.0, 40, 120.0, 120.0, 0.05)
        for i, t in enumerate(fridge_ts)
    ]
    clusters = cluster_events(kettle_events + oven_events + fridge_events, span_days=2.0)
    assert len(clusters) == 3
    fridge_c = next(c for c in clusters if c.scale == "low")
    high_c = sorted((c for c in clusters if c.scale == "high"), key=lambda c: c.features[11])
    kettle_c, oven_c = high_c
    assert fridge_c.features[12] >= 0.8  # night_fraction
    assert oven_c.features[11] >= 0.8  # burst_fraction
    assert kettle_c.features[11] == 0.0  # isolated boils -> zero burst_fraction


def test_match_cluster_is_symmetric_and_respects_scale():
    cluster = Cluster(
        scale="high",
        power_med=2000.0,
        dur_med=6.0,
        count=5,
        features=(1.0,) * 15,
        events=(),
    )
    near = Event(0, 6, 0, "high", 2100.0, 6, 2100.0, 2100.0, 0.02)
    far = Event(0, 6, 0, "high", 2900.0, 6, 2900.0, 2900.0, 0.02)
    wrong_scale = Event(0, 6, 0, "low", 2000.0, 6, 2000.0, 2000.0, 0.02)
    assert match_cluster(near, cluster)
    assert not match_cluster(far, cluster)
    assert not match_cluster(wrong_scale, cluster)


def test_cluster_truth_assigns_dominant_single_label_or_unknown():
    evs = (
        Event(2, 5, 30, "high", 2000.0, 4, 2000.0, 2000.0, 0.01),
        Event(10, 14, 150, "high", 2000.0, 4, 2000.0, 2000.0, 0.01),
        Event(20, 24, 300, "high", 2000.0, 4, 2000.0, 2000.0, 0.01),
    )
    cluster = Cluster("high", 2000.0, 4.0, 3, (1.0,) * 15, evs)
    kettle = np.zeros(30)
    for ev in evs:
        kettle[ev.start : ev.end] = 2000.0
    zeros = np.zeros(30)
    assert (
        cluster_truth(
            cluster,
            {
                "Kettle": kettle,
                "Microwave": zeros,
                "Fridge": zeros,
                "Washing Machine": zeros,
                "Dishwasher": zeros,
            },
        )
        == "Kettle"
    )
    assert (
        cluster_truth(
            cluster,
            {
                "Kettle": zeros,
                "Microwave": zeros,
                "Fridge": zeros,
                "Washing Machine": zeros,
                "Dishwasher": zeros,
            },
        )
        == "Unknown"
    )


def test_allocate_preserves_nonnegative_energy_balance_with_always_on():
    watts = np.array([100.0, 2100.0, 2100.0, 100.0, np.nan])
    base = np.array([80.0, 80.0, 80.0, 80.0, np.nan])
    ev = Event(1, 3, 15, "high", 2000.0, 2, 2000.0, 2000.0, 0.0)
    out = allocate(watts, base, [("Kettle", ev, 0.9)])
    assert out["Always On"][0] == 80.0
    assert out["Other"][0] == 20.0
    np.testing.assert_allclose(sum(out.values()), watts, equal_nan=True)


def test_train_fleet_handles_empty_validation_without_crashing():
    pytest.importorskip("sklearn")
    fit_rows = [
        (
            (1.0, 2500.0, 0.03, 6.0, 0.2, 0.02, 60.0, 1.0, 4.0, 180.0, 90.0, 0.0, 0.0, 0.4, 0.3),
            "Kettle",
        ),
        (
            (1.0, 2400.0, 0.04, 7.0, 0.2, 0.02, 70.0, 1.0, 3.0, 200.0, 100.0, 0.0, 0.0, 0.5, 0.2),
            "Kettle",
        ),
        (
            (0.0, 120.0, 0.05, 45.0, 0.2, 0.04, 22.0, 1.0, 24.0, 60.0, 50.0, 0.0, 0.25, 0.15, 0.2),
            "Fridge",
        ),
        (
            (0.0, 130.0, 0.06, 40.0, 0.2, 0.04, 21.0, 1.0, 22.0, 65.0, 55.0, 0.0, 0.25, 0.15, 0.2),
            "Fridge",
        ),
        (
            (1.0, 2500.0, 0.05, 6.0, 0.3, 0.03, 60.0, 1.0, 10.0, 5.0, 3.0, 0.85, 0.0, 0.1, 0.8),
            "Unknown",
        ),
        (
            (1.0, 2600.0, 0.06, 5.0, 0.3, 0.03, 55.0, 1.0, 12.0, 4.0, 3.0, 0.90, 0.0, 0.1, 0.8),
            "Unknown",
        ),
    ]
    _model, thresholds, counts, evidence = train_fleet(fit_rows, {})
    assert evidence == {}
    assert thresholds == {}
    assert counts["Kettle"] == 2 and counts["Unknown"] == 2


def test_refit_preserves_meter_and_combines_metered_cooling_channels(tmp_path):
    pd.DataFrame(
        {
            "Unix": [0, 15],
            "Aggregate": [4, 12_000],
            "Appliance1": [40, 41],
            "Appliance2": [50, 51],
            "Appliance4": [0, 0],
            "Appliance8": [0, 0],
            "Appliance9": [0, 0],
            "Issues": [0, 1],
        }
    ).to_csv(tmp_path / "CLEAN_House8.csv", index=False)
    frame = nilm_sense.read_house(tmp_path, 8, 1, source=False)
    np.testing.assert_array_equal(frame["Aggregate"], [4, 12_000])
    np.testing.assert_array_equal(frame["Fridge"], [90, 92])
    np.testing.assert_array_equal(frame["Issues"], [0, 1])


def test_allocate_keeps_meter_balance_when_baseload_is_unavailable():
    watts = np.array([120.0, np.nan])
    out = allocate(watts, np.array([np.nan, np.nan]), [])
    np.testing.assert_allclose(sum(out.values()), watts, equal_nan=True)


def test_constant_plug_load_does_not_label_an_unrelated_event():
    events = tuple(Event(i, i + 5, i * 15, "high", 2000, 5, 2000, 2000, 0) for i in (4, 14, 24))
    cluster = Cluster("high", 2000, 5, 3, (0,) * 15, events)
    assert cluster_truth(cluster, {"Kettle": np.full(35, 2000.0)}) == "Unknown"


def test_score_matches_use_burst_group_and_abstain_on_unknown_competitors():
    event = Event(2, 7, 30, "high", 2400, 5, 2400, 2400, 0)
    later = Event(22, 27, 330, "high", 2400, 5, 2400, 2400, 0)
    named = Cluster("high", 2400, 5, 3, (0,) * 15, ())
    unnamed = Cluster("high", 2400, 5, 3, (0,) * 15, (), bursty=True)
    assert (
        nilm_sense.match_events([event, later], [("Kettle", named, 0.9), (None, unnamed, 0.6)])
        == []
    )
    assert nilm_sense.match_events([event], [("Kettle", named, 0.9)]) == [("Kettle", event, 0.9)]
    assert nilm_sense.match_events([event], [("Kettle", named, 0.9), (None, named, 0.6)]) == []


def test_calibration_requires_correct_clusters_from_multiple_homes(monkeypatch):
    ensemble = pytest.importorskip("sklearn.ensemble")

    class ConfidentKettle:
        classes_ = np.array(["Kettle", "Unknown"])

        def __init__(self, **kwargs):
            pass

        def fit(self, x, y):
            pass

        def predict_proba(self, rows):
            return np.tile([0.95, 0.05], (len(rows), 1))

    monkeypatch.setattr(ensemble, "RandomForestClassifier", ConfidentKettle)
    feature = (0.0,) * 15
    kettle = (feature, "Kettle")
    fit = [kettle, (feature, "Unknown")]

    _, thresholds, _, evidence = train_fleet(fit, {7: [kettle] * 3})
    assert thresholds == {}
    assert evidence["Kettle"][0]["correct_homes"] == [7]

    _, thresholds, _, evidence = train_fleet(fit, {7: [kettle] * 2, 20: [kettle]})
    assert thresholds == {"Kettle": 0.45}
    assert evidence["Kettle"][0] == {
        "threshold": 0.45,
        "accepted": 3,
        "correct": 3,
        "correct_homes": [7, 20],
    }
