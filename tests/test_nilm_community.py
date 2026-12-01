from scripts import nilm_sense as s
from scripts.nilm_community import evaluate, recognize


def event(t, watts=120):
    return s.Event(t, t + 12, 15 * t, "low", watts, 12, watts, watts, 0)


def test_ambiguous_or_unmatched_example_abstains():
    e = event(0)
    assert recognize(e, [("Fridge", e), ("Microwave", e)]) is None
    assert recognize(event(15, 180), [("Fridge", e)]) is None


def test_only_repeats_after_naming_support_identity():
    events = [event(20 * i) for i in range(6)]
    lib = [("Fridge", events[0])]
    votes = dict.fromkeys(events, "Fridge")
    votes[events[-1]] = "Unknown"
    assert evaluate([events], votes, lib)["unverified"] == 1
    assert evaluate([events[:4]], votes, lib)["unverified"] == 1
    assert evaluate([events[:5]], votes, lib)["supported"] == 1
    assert evaluate([events[:5]], votes, lib, 1)["contradicted"] == 1
