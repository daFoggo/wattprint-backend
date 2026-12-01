import numpy as np

from scripts.nilm_phase_tracks import retrieve, trackers


def test_tracker_keeps_anonymous_phase_step_and_resets_across_gap():
    x = np.full(80, 300.0)
    x[5:25] += 80
    x[35:55] += 80
    x[45] = np.nan
    amps, output = trackers(x)
    row = output[np.argmin(abs(amps - 80))]
    np.testing.assert_allclose(row[5:25], 80)
    assert not row[25:].any()


def test_retrieval_requires_a_compatible_external_profile():
    c = [(3, 10, 0, np.array([80, 40, 80]), {})]
    assert retrieve(c, {}) is None
    assert retrieve(c, {"B": np.array([400, 40, 80])}) is None
    assert retrieve(c, {"B": np.array([80, 40, 80])}) == (0, 3, "B")


def test_feedback_scores_only_later_days_and_honors_query_budget(monkeypatch):
    from scripts import nilm_phase_tracks as probe

    monkeypatch.setattr(probe, "DAY", 16)
    x = np.zeros((2, 48))
    x[1, 16:] = 100
    truth = x[1].copy()
    ranked = [(0, 9, 0.2), (1, 1, 0.8)]
    result = probe.query_replay(x, truth, np.ones(48, dtype=bool), ranked)
    assert result["disagreement"]["answered"] == 1
    assert result["disagreement"]["bins"] == 16
    assert result["disagreement"]["energy_f1"] == 1
    assert result["none"]["energy_f1"] == 0


def test_physical_audit_tests_against_each_plug(monkeypatch):
    from scripts import nilm_phase_tracks as probe

    monkeypatch.setattr(probe, "DAY", 16)
    track = np.tile(np.r_[np.full(8, 100), np.zeros(8)], 2)
    refs = {"matches": track, "opposite": 100 - track}
    ranked = [(0, 4, 0.0, np.array([100, 8, 16]), {})]
    rows, donors = probe.audit_devices(
        track[None, :], refs, np.ones(32, dtype=bool), ranked, [(1, 100)]
    )
    assert list(donors) == ["matches"]
    assert rows["matches"]["test"]["energy_f1"] == 1
    assert rows["opposite"]["test"]["energy_f1"] == 0
