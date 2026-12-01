from types import SimpleNamespace

import numpy as np

from scripts.nilm_injection import event_matches, inject


def test_injection_preserves_background_and_distinct_load_windows():
    background = np.full(86400, 125.0)
    total, truth = inject(background, [[np.full(30, 900.0)], [np.full(20, 300.0)]])
    np.testing.assert_equal(total - truth.sum(axis=0), background)
    assert not (truth[0] * truth[1]).any()
    assert truth.sum() == 33000


def test_event_match_does_not_count_same_reference_twice():
    e = SimpleNamespace(start=2, end=5)
    assert event_matches([e, e], [(30, 75)], 15) == 1
    assert event_matches([e], [(75, 120)], 15) == 0
