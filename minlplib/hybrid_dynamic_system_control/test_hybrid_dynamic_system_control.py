from itertools import pairwise

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.hybrid_dynamic_system_control.gamspy_model import build_model, solve

VALUES = {
    0: ("hybriddynamic_fixed", 1.47377778),
    0.2: ("hybriddynamic_var", 1.53641516),
}


@pytest.mark.parametrize("change", VALUES)
def test_hybrid_dynamic_system_control(change: float):
    name, reference = VALUES[change]
    model = build_model(change)
    solve(model)
    assert model.status == gp.ModelStatus.Integer
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, abs=1e-7)

    lengths = model.container["length"].toDense()[1:]
    states = model.container["x"].toDense()
    assert sum(lengths) == pytest.approx(2)
    assert min(lengths) >= 0.2 * (1 - change) - 1e-9
    assert max(lengths) <= 0.2 * (1 + change) + 1e-9
    assert states[0] == -2
    for length, (before, after) in zip(lengths, pairwise(states), strict=True):
        below = after < 1e-7 and after - before == pytest.approx(3 * length)
        above = after > -1e-7 and after - before == pytest.approx(length)
        assert below or above
        if change:
            assert before * after >= -1e-6
    objective = (states[-1] - 5 / 3) ** 2 + np.dot(lengths, states[1:] ** 2)
    assert objective == pytest.approx(model.objective_value, abs=1e-7)
