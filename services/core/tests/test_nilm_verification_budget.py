import numpy as np
import pandas as pd

from scripts import nilm_verification_budget as budget
from scripts.nilm_sense import Event


def test_independent_plug_step_rejects_ambiguous_or_missing_channel_data():
    e = Event(4, 8, 60, "low", 90, 4, 90, 90, 0)
    frame = pd.DataFrame({"Fridge": [10] * 4 + [100] * 4 + [10] * 4})
    assert budget.plug_steps([e], frame)[e] == "Fridge"
    assert budget.plug_steps([e], frame.assign(Microwave=frame.Fridge))[e] == "Unknown"
    frame.loc[5, "Fridge"] = np.nan
    assert budget.plug_steps([e], frame)[e] == "Unknown"


def test_queries_charge_unverified_attempts_and_respect_budget():
    donors = [(1, [0.0, 0.0], "Unknown"), (2, [1.0, 0.0], "Fridge")]
    chosen = budget.select("demand", donors, np.array([[1.0], [0.0]]), np.ones(1), 10, 1)
    assert chosen == [0]
    result = budget.score(
        donors,
        [(3, None, None, "Fridge", "supported", "Fridge:Appliance1")],
        chosen,
        np.zeros((2, 1)),
    )
    assert result["resolved_queries"] == result["supported_home_classes"] == 0
