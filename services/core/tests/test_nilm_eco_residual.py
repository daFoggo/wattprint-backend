import numpy as np

from scripts.nilm_eco_residual import PREFIX, allocate, excess_stats


def test_allocation_uses_one_max_per_class_and_keeps_a_conserved_residual():
    total = np.array([150.0, 290.0, np.nan])
    tracks = {0: np.ones(PREFIX + 3, bool), 1: np.ones(PREFIX + 3, bool)}
    profiles = {0: np.array([np.log(100) / 0.09]), 1: np.array([np.log(140) / 0.09])}
    assigned, other = allocate(total, profiles, tracks, dict.fromkeys(tracks, "cooling"))
    np.testing.assert_allclose(assigned["cooling"], [140, 140, np.nan])
    np.testing.assert_allclose(other, [10, 150, np.nan])
    np.testing.assert_allclose(sum(assigned.values()) + other, total)


def test_residual_error_reports_both_directions():
    total = np.array([200, 200, 200])
    row = excess_stats(
        total, np.array([80, 30, 0]), np.array([50, 50, 200]), np.array([1, 1, 0], bool)
    )
    assert row["overallocated_mae_w"] == 15
    assert row["underallocated_mae_w"] == 10
    assert row["other_mae_w"] == 25
