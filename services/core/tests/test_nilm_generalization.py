import numpy as np

from scripts import nilm_generalization as n


def test_pairing_recovers_nested_loads_without_requiring_same_mains_baseline():
    watts = np.r_[
        np.full(6, 100), np.full(10, 220), np.full(8, 1520), np.full(10, 1400), np.full(6, 100)
    ]
    events = n.paired_events(watts, np.arange(len(watts)) * 15)
    assert [(ev.start, ev.end, ev.watts) for ev in events] == [(6, 24, 120), (16, 34, 1300)]


def test_pairing_merges_ramps_and_does_not_reuse_a_fall_or_cross_a_gap():
    watts = np.array(
        [100, 100, 500, 1000, 1000, 1000, 550, 100, 100, 1000, 1000, np.nan, 1000, 1000, 100, 100],
        dtype=float,
    )
    events = n.paired_events(watts, np.arange(len(watts)) * 15)
    assert len(events) == 1
    assert (events[0].start, events[0].end, events[0].watts) == (2, 6, 900)


def test_baseload_only_reads_history():
    a = np.full(120, 150.0)
    b = a.copy()
    b[63:] = 0
    np.testing.assert_array_equal(n.baseload(a, 48)[:63], n.baseload(b, 48)[:63])


def test_holdout_gate_requires_independent_support_and_never_counts_abstention_as_precision():
    good = {
        "coverage": 0.97,
        "aggregate_coverage": 0.97,
        "reference_coverage": 0.97,
        "positive_intervals": 12,
        "precision": 0.8,
        "recall": 0.4,
        "energy_f1": 0.5,
    }
    assert n.promotion([good] * 3)
    assert not n.promotion([good] * 2)
    assert not n.promotion([good] * 2 + [dict(good, precision=None)])
    assert not n.promotion([good] * 3 + [dict(good, coverage=0.8)])


def test_plegma_builds_full_horizon_without_using_plug_quality_to_hide_meter(tmp_path):
    folder = tmp_path / "House_02" / "Electric_data"
    folder.mkdir(parents=True)
    (folder / "2022-10.csv").write_text(
        "timestamp,P_agg,fridge,issues\n"
        "2022-10-01 00:00:00,100,50,0\n"
        "2022-10-01 00:00:10,200,70,1\n",
        encoding="utf-8",
    )
    (folder / "2022-11.csv").write_text(
        "timestamp,P_agg,fridge,issues\n2022-11-01 00:00:00,150,55,0\n",
        encoding="utf-8",
    )
    frame = n.read_plegma(tmp_path, 2)
    assert len(frame) == n.HORIZON
    assert frame.iloc[0].to_dict() == {"Aggregate": 150, "Fridge": 60, "Issues": 1}
    assert np.isnan(frame.iloc[1]["Aggregate"])


def test_distinct_signatures_stay_separate_under_transitive_power_chain():
    powers = [80, 85, 90, 95, 100, 105, 110]
    events = [
        n.v2.Event(i * 8, i * 8 + 30, i * 120, "low", power, 30, power, power, 0)
        for i, power in enumerate(powers * 4)
    ]
    groups = n.cluster(events, bounded=True)
    assert len(groups) > 1
    assert sum(group.count for group in groups) == len(events)
    assert all(len({n.signature(ev) for ev in group.events}) == 1 for group in groups)


def test_one_submeter_cycle_cannot_label_two_overlapping_candidates():
    import pandas as pd

    aggregate = np.full(24, 100.0)
    aggregate[5:15] += 600
    aggregate[7:17] += 600
    plug = np.zeros(24)
    plug[6:16] = 600
    frame = pd.DataFrame(
        {"Aggregate": aggregate, "Microwave": plug},
        index=pd.date_range("2023-01-01", periods=24, freq="15s", tz="UTC"),
    )
    events = n.paired_events(aggregate, n.timestamps(frame))
    assert len(events) == 2
    assert list(n.truth_votes(events, frame).values()).count("Microwave") <= 1


def test_overlapping_predictions_conserve_meter_and_keep_missing_rows(monkeypatch):
    import pandas as pd

    one = np.r_[
        np.full(6, 100), np.full(10, 220), np.full(8, 1520), np.full(10, 1400), np.full(6, 100)
    ]
    prefix = np.tile(one, 4)
    monkeypatch.setattr(n, "OBSERVE", len(prefix))

    class ExampleFleet:
        classes_ = ["Fridge", "Kettle"]

        def predict_proba(self, points):
            return np.array([[0.1, 0.9] if row[0] else [0.9, 0.1] for row in points])

    watts = np.r_[prefix, one, np.nan]
    series = pd.Series(watts, index=pd.date_range("2023-01-01", periods=len(watts), freq="15s"))
    output = n.estimates(series, ExampleFleet(), {"Fridge": 0.8, "Kettle": 0.8}, "bounded")
    assert output["Fridge"][len(prefix) + 20] == 120
    assert output["Kettle"][len(prefix) + 20] == 1300
    np.testing.assert_allclose(sum(output.values()), watts)
