import numpy as np

from scripts.nilm_native_motifs import enroll, transfer


def test_ambiguous_prefix_cannot_enter_community_library():
    feature = (5, 4, np.ones(16))
    rows = [
        {"id": 1, "meter": plug, "prefix_matches": 2, "prefix_predicted": 2, "verified": True}
        for plug in ("one", "two")
    ]
    assert (
        list(
            enroll(
                {"candidate_matches": rows}, {1: feature}, dict.fromkeys(("one", "two"), "cooling")
            )
        )
        == []
    )


def test_shape_can_reject_similar_level_and_duration():
    first = (5, 4, np.ones(16))
    other = (5, 4, np.linspace(0, 2, 16))
    library = [("cooling", first), ("microwave", other)]
    assert transfer({0: first}, library, compare_shape=False) == {}
    assert transfer({0: first}, library, compare_shape=True) == {0: "cooling"}


def test_donor_representatives_deduplicate_and_keep_distinct_patterns():
    from scripts.nilm_native_motifs import representatives

    flat = np.ones(16)
    options = [
        ("cooling", (5, 4, flat), (1, 20)),
        ("cooling", (5.01, 4.01, flat), (1, 10)),
        ("cooling", (5, 5, flat), (1, 5)),
    ]
    assert [(name, x[1]) for name, x in representatives(options)] == [
        ("cooling", 4),
        ("cooling", 5),
    ]
