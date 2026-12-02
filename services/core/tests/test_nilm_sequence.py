import numpy as np

from scripts.nilm_sequence import features, predictions


def test_features_are_causal_and_do_not_cross_meter_gaps():
    watts = np.full(140, 200.0)
    changed = watts.copy()
    changed[95:] += 100
    np.testing.assert_array_equal(features(watts, (4, 16))[:95], features(changed, (4, 16))[:95])
    watts[100] = np.nan
    assert not np.isfinite(features(watts, (4, 16))[115]).all()
    assert np.isfinite(features(watts, (4, 16))[116]).all()


def test_rejected_states_remain_unattributed_and_watts_conserved():
    app, other = predictions(
        np.array([100.0, 100.0]),
        np.array([[0.9, 0.9, 0.1], [0.1, 0.1, 0.1]]),
        np.array([[90.0, 90.0, 0.0], [90.0, 90.0, 0.0]]),
        np.array([0.5, 0.5, 0.5]),
    )
    np.testing.assert_allclose(app.sum(axis=1) + other, [100, 100])
    np.testing.assert_allclose(app[1], 0)
