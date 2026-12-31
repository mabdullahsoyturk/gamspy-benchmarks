import pytest

from common.reference import Published
from minlplib.gas_pipeline_design.data_loader import load
from minlplib.gas_pipeline_design.gamspy_model import STARTS, choose_starts, solve


def test_gas_pipeline_design():
    data = load()
    model = solve(data, choose_starts(data, STARTS))
    assert Published(6999381.562, "MINLPLib, gasnet").matches(model.objective_value)

    # Follow the gas from the start, and add up the cost.
    names = ("length", "diameter", "flow", "high", "low", "ratio", "build")
    length, diameter, flow, high, low, ratio, build = (
        model.container[name].toDict() for name in names
    )
    cost = 0.0

    def compress(station: str, gas: float) -> float:
        nonlocal cost
        used = round(build[station])
        assert ratio[station] == pytest.approx(1) or used
        assert ratio[station] <= 2 + 1e-6
        gas *= 1 - 0.005 * used
        work = 1.26 / 0.26 * (ratio[station] ** (0.88 * 0.26 / 1.26) - 1)
        cost += 10000 * used + 78 * 0.08531 * 520 * gas * work
        return gas

    def follow(pipe: str) -> None:
        nonlocal cost
        drop = high[pipe] ** 2 - low[pipe] ** 2
        carried = 871e-6 * diameter[pipe] ** (8 / 3) * (drop / length[pipe]) ** 0.5
        assert flow[pipe] == pytest.approx(carried)
        assert 2 - 1e-6 <= length[pipe] <= 200
        assert 200 - 1e-6 <= low[pipe] <= high[pipe] <= 1000 + 1e-6
        assert diameter[pipe] <= (36 if pipe.startswith("trunk") else 18) + 1e-6
        cost += 870 * length[pipe] * diameter[pipe]

    pressure, gas = 500.0, 600.0
    for pipe in ("trunk-1", "trunk-2", "trunk-3"):
        gas = compress(pipe, gas)
        assert flow[pipe] == pytest.approx(gas)
        assert high[pipe] == pytest.approx(pressure * ratio[pipe])
        follow(pipe)
        pressure = low[pipe]
    gas = compress("junction", gas)
    assert flow["north-1"] + flow["south-1"] == pytest.approx(gas)
    trunk = sum(length[f"trunk-{number}"] for number in (1, 2, 3))
    for branch, distance, end in (("north", 175, 600), ("south", 200, 300)):
        before, gas = pressure, flow[f"{branch}-1"]
        for number in range(1, 5):
            pipe = f"{branch}-{number}"
            station = pipe if number > 1 else "junction"
            if number > 1:
                gas = compress(pipe, gas)
            assert flow[pipe] == pytest.approx(gas)
            assert high[pipe] == pytest.approx(before * ratio[station])
            follow(pipe)
            before = low[pipe]
        assert before == pytest.approx(end)
        total = trunk + sum(length[f"{branch}-{number}"] for number in range(1, 5))
        assert total == pytest.approx(distance)
    assert cost == pytest.approx(model.objective_value)
