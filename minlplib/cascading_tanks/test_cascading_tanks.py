import gamspy as gp
import pytest

from common.reference import Published
from minlplib.cascading_tanks.gamspy_model import build_model, solve


def test_cascading_tanks():
    model = build_model()
    solve(model)
    assert model.status == gp.ModelStatus.Integer
    reference = Published(9.16347939, "MINLPLib, casctanks")
    assert reference.matches(model.objective_value)
    assert model.objective_value == pytest.approx(9.16347939, abs=1e-6)

    # Follow the water step by step. The numbers are from the source.
    m = model.container
    level = m["level"].toDense()[1:]
    opening = m["opening"].toDense()
    lengths = m["length"].toDense()[1:]
    assert sum(lengths) == pytest.approx(180)
    assert min(lengths) >= 7.2 - 1e-9
    assert max(lengths) <= 10.8 + 1e-9
    assert opening[:, 1:].min() >= 0.25 - 1e-9
    assert opening[:, 1:].max() <= 1.25 + 1e-9
    assert level[:, 0] == pytest.approx(0.1)
    assert level[:, -1] == pytest.approx(0.75)

    limits = m["level"].records.set_index(["v", "t"])[["lower", "upper"]]
    assert limits.loc[("1", "10")].to_list() == [0.05, 1]
    assert limits.loc[("3", "20")].to_list() == [0.75, 0.75]

    total = 0
    for t, length in enumerate(lengths, 1):
        flow = 0.1 * opening[0, t]
        for tank in range(3):
            drop = level[tank, t]
            if tank < 2:
                drop -= max(level[tank + 1, t] - 0.5, 0)
            next_flow = 0.1 * opening[tank + 1, t] * drop**0.5
            change = length * (flow - next_flow) / 2
            assert level[tank, t] == pytest.approx(
                level[tank, t - 1] + change, abs=1e-6
            )
            total += length * (level[tank, t] - 0.75) ** 2
            flow = next_flow
            if tank > 0:
                # The water is on the same side of the inlet during a step.
                before, after = level[tank, t - 1] - 0.5, level[tank, t] - 0.5
                assert before * after >= -1e-6
    assert total == pytest.approx(model.objective_value, abs=1e-6)
