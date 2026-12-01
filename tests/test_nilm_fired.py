import json
import struct

import numpy as np
import pytest

from scripts.nilm_fired import read_day, summarize


def test_fired_rejects_truncated_payload(tmp_path):
    path = tmp_path / "day.bin"
    header = json.dumps({"t0": 10, "sampleRate": 50, "length": 2, "measures": ["p"]}).encode()
    prefix = struct.pack("<I", len(header)) + header
    path.write_bytes(prefix + bytes((-len(prefix)) % 4) + struct.pack("<f", 20))
    with pytest.raises(ValueError, match="payload"):
        read_day(path)


def test_full_seconds_and_bins_preserve_gaps():
    values = np.arange(15 * 50, dtype=float)
    assert summarize(values, 50)[0] == 24.5
    values[99] = np.nan
    seconds = summarize(values, 50)
    assert np.isnan(seconds[1])
    assert np.isnan(summarize(seconds, 15)[0])


def test_future_bins_do_not_change_completed_prediction_features():
    from scripts.nilm_fired import ARMS, feature_matrix

    values = np.ones((90, 3))
    changed = values.copy()
    changed[60:] *= 9
    for arm in ARMS:
        np.testing.assert_array_equal(
            feature_matrix(values, arm)[0], feature_matrix(changed, arm)[0]
        )


def test_scores_energy_units_and_undefined_empty_class():
    from scripts.nilm_fired import scores

    data = np.column_stack([np.full(240, 1000.0), np.zeros(240)])
    metrics = scores(data, data)
    assert metrics["fridge"]["true_kwh"] == 1
    assert metrics["fridge"]["energy_f1"] == 1
    assert metrics["kettle"]["energy_f1"] is None


def test_coverage_guard_detects_short_or_inconsistent_cache():
    from scripts.nilm_fired import check_coverage

    with pytest.raises(ValueError, match="common coverage"):
        check_coverage("day", {"expected": 5757, "paired": 5757, "valid": 5469}, [5469])
    with pytest.raises(ValueError, match="common coverage"):
        check_coverage("day", {"expected": 5757, "paired": 5757, "valid": 5470}, [5469])
    check_coverage("day", {"expected": 5757, "paired": 5757, "valid": 5470}, [5470])
