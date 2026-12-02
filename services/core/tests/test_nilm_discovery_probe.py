import numpy as np

from scripts.nilm_discovery_probe import DAY, choose_cutoff


def test_target_suffix_cannot_affect_confirmation_threshold():
    n = DAY * 2
    truth = np.tile(np.r_[np.full(15, 100.0), np.zeros(15)], n // 30)
    outputs = np.column_stack([truth > 40, truth / 300])
    prefix = np.arange(n) < DAY
    cutoff = choose_cutoff(np.full(n, 500.0), truth, outputs, prefix)
    assert cutoff is not None
    truth[DAY:] = 10000
    outputs[DAY:] = 0
    assert choose_cutoff(np.full(n, 500.0), truth, outputs, prefix) == cutoff


def test_confirmation_abstains_with_no_measured_off_periods():
    truth = np.full(DAY, 100.0)
    assert choose_cutoff(truth, truth, np.ones((DAY, 2)), np.ones(DAY, dtype=bool)) is None
