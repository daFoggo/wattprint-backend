import numpy as np

from scripts.nilm_heating_groups import DAY, issue, nominate


def test_group_needs_repeated_days_and_bounded_spread():
    x = np.array([[0.0, 3.0, 1.0, 0.0]] * 3 + [[0.0, 3.0, 1.0, 6.0]])
    assert nominate(x, np.arange(4)) == []
    group = nominate(x, np.array([0, 100, DAY, DAY + 100]))
    assert group[0][1] == [0, 1, 2]


def test_named_groups_abstain_on_conflicting_sources():
    x = np.ones((1, 4))
    assert issue(x, [("Kettle", x[0]), ("Dishwasher", x[0])], 1) == {}
    assert issue(x, [("Kettle", x[0])], 1) == {0: "Kettle"}
