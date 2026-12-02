import numpy as np

from scripts.nilm_heating_context import align, context


def test_conflicting_candidates_cannot_claim_same_reference():
    refs = {
        "Dishwasher": (np.array([10]), np.array([500])),
        "Washing Machine": (np.array([13]), np.array([500])),
    }
    assigned, near = align(np.array([9, 11]), np.array([500, 500]), refs)
    assert assigned == {}
    assert near == {0, 1}


def test_relative_context_is_invariant_to_background_offset():
    signal = np.r_[np.full(150, 300), np.full(150, 800)]
    kwargs = {"rich": True, "relative": True}
    args = (np.array([150]), np.array([500]))
    np.testing.assert_equal(context(signal, *args, **kwargs), context(signal + 75, *args, **kwargs))
