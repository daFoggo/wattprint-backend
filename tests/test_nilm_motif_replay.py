import numpy as np

from scripts.nilm_injection import CUT, reference_events
from scripts.nilm_motif_replay import assess


def test_stable_motif_requires_matching_prefix_and_suffix():
    truth = np.zeros((2, CUT + 1500))
    for t in (200, 600, CUT + 100, CUT + 700):
        truth[1, t : t + 100] = 800
    clean = np.full(truth.shape[1], 125.0)
    row = assess(clean + truth.sum(axis=0), truth, clean, [[], []], 1, False)
    assert row["stable_ids"] == 1
    assert row["candidate_results"][0]["negative_events"] == 0
    no_prefix = truth.copy()
    no_prefix[:, :CUT] = 0
    assert (
        assess(clean + no_prefix.sum(axis=0), no_prefix, clean, [[], []], 1, False)["stable_ids"]
        == 0
    )


def test_reference_event_remains_one_episode_across_small_gap():
    truth = np.r_[0, np.full(40, 500), 0]
    valid = np.ones(len(truth), bool)
    valid[20] = False
    assert reference_events(truth, valid) == [(1, 41)]
    valid[15:25] = False
    assert reference_events(truth, valid) == []
