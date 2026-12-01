import numpy as np

from scripts.nilm_redd_discovery import amplitude_bank, predict


def test_future_only_repeats_cannot_nominate_candidate():
    mains = np.zeros((5, 2, 5760))
    for day in (2, 3, 4):
        for start in (20, 100, 180, 260):
            mains[day, 0, start : start + 20] = 90
    assert amplitude_bank(mains, (0,))[0] == {}
    mains[0] = mains[2]
    profiles, tracks = amplitude_bank(mains, (0,))
    assert profiles.keys() == tracks.keys()
    assert any(track[2 * 5760 :].sum() == 240 for track in tracks.values())


def test_library_abstains_for_conflicting_labels():
    shape = np.array([1.0, 2.0])
    profiles = {"candidate": shape}
    assert predict(profiles, []) == {}
    assert predict(profiles, [("microwave", shape)]) == {"candidate": "microwave"}
    assert predict(profiles, [("microwave", shape), ("refrigerator", shape)]) == {}


def test_repeat_profile_excludes_future_and_gaps():
    from scripts.nilm_redd_discovery import DAY, repeat_profile

    track = np.zeros(3 * DAY, dtype=bool)
    for start in (10, 70, 200, 250):
        track[start : start + 12] = True
    valid = np.ones_like(track)
    valid[90:200] = False
    profile = repeat_profile(np.array([20, 1]), track, valid)
    track[2 * DAY :] = True
    np.testing.assert_allclose(repeat_profile(np.array([20, 1]), track, valid), profile)
    assert np.isclose(profile[3], np.log(55) / np.log(2))
