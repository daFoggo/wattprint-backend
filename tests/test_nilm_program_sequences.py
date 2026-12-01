import numpy as np

from scripts.nilm_program_sequences import DAY, Sequence, nominate, reference, replay


def test_program_reference_accepts_small_observation_gaps():
    power = np.zeros(320)
    power[80:120] = 35
    power[150:230] = 300
    valid = np.ones(len(power), dtype=bool)
    valid[160:166] = False
    assert reference(power, valid) == [(80, 230)]
    valid[180:195] = False
    assert reference(power, valid) == []


def test_nomination_needs_three_distinct_days_and_does_not_allocate_new_ids():
    sequences = [Sequence(day * DAY + 100, day * DAY + 200, day * DAY + 150) for day in range(3)]
    vectors = np.ones((3, 5))
    assert len(nominate(sequences[:2], vectors[:2])) == 0
    bank = nominate(sequences, vectors)
    assert bank.shape == (1, 5)
    assert replay(bank, sequences, vectors + 2) == [[]]
    assert replay(bank, sequences, vectors) == [sequences]
