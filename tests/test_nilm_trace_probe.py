import numpy as np

from scripts.nilm_trace_probe import first_cycle, predict


def test_multistate_donor_cycle_survives_a_quiet_gap():
    values = np.r_[np.zeros(30), [1500, 1600], np.zeros(10), [1700, 1600], np.zeros(30)]
    trace = first_cycle(values, "Washing Machine")
    np.testing.assert_equal(trace, values[28:46])
    values[35] = np.nan
    assert first_cycle(values, "Washing Machine") is None


def test_recovers_trace_in_constant_background_and_abstains_across_missing_data():
    trace = np.array([0, 0, 300, 900, 350, 1500, 0, 0], dtype=float)
    x = np.r_[np.full(12, 200), 200 + trace, np.full(12, 200)]
    lib = [("Washing Machine", trace)]
    pred = predict(x, lib, False)
    np.testing.assert_allclose(pred["Washing Machine"], x - 200)
    assert predict(x, lib, True)["Washing Machine"].sum() == 0
    x[16] = np.nan
    assert predict(x, lib, False)["Washing Machine"].sum() == 0
