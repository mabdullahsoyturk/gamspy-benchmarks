import gamspy as gp
import pytest

from common.reference import Published
from minlplib.process_water_network.data_loader import Data, load
from minlplib.process_water_network.gamspy_model import build_model, solve


def follow_water(data: Data, flow: dict, after: dict) -> float:
    """Follow the water through the plant, and return the cost in a year."""
    flow = {pipe: value for pipe, value in flow.items() if value > 1e-7}
    processes, units = list(data.water.index), list(data.units.index)
    assert all(end != "fresh" and start != end for start, end in flow)
    assert ("fresh", "river") not in flow

    def into(node: str) -> float:
        return sum(value for (_, end), value in flow.items() if end == node)

    def out_of(node: str) -> float:
        return sum(value for (start, _), value in flow.items() if start == node)

    cost = data.hours * data.water_price * out_of("fresh")
    for node in processes + units:
        assert into(node) == pytest.approx(out_of(node), abs=1e-5)
    for contaminant in data.dirt.columns:

        def arrives(node: str, j: str = contaminant) -> float:
            return sum(
                value * after[start, j]
                for (start, end), value in flow.items()
                if end == node and start != "fresh"
            )

        for node in processes:
            assert into(node) == pytest.approx(data.water[node])
            limit = data.limit.loc[node, contaminant]
            assert arrives(node) <= limit * into(node) + 1e-3
            total = arrives(node) + 1000 * data.dirt.loc[node, contaminant]
            assert after[node, contaminant] * into(node) == pytest.approx(total)
        for node in units:
            left = (1 - data.removal.loc[node, contaminant]) * arrives(node)
            assert after[node, contaminant] * into(node) == pytest.approx(left)
        assert arrives("river") <= data.river_limit * into("river") + 1e-3
    for node in units:
        size = (into(node) + data.smallest) ** data.unit_exponent
        cost += data.yearly_share * data.units.loc[node, "investment"] * size
        cost += data.hours * data.units.loc[node, "operating"] * into(node)
    possible = len(processes + units) * (len(processes + units) + 1)
    for value in [*flow.values(), *[0] * (possible - len(flow))]:
        size = (value + data.smallest) ** data.pipe_exponent
        cost += data.yearly_share * data.pipe_factor * size
        cost += data.yearly_share * data.pipe_fixed * (value > 0)
        cost += data.hours * data.pumping * value
    return cost


@pytest.mark.parametrize(
    ("name", "cost", "published"),
    [
        ("waternd1", 606763.1675, 606763.1675),
        ("waternd2", 1062684.484, 1062685.084),
    ],
)
def test_process_water_network(name: str, cost: float, published: float):
    data = load(name)
    model = build_model(data)
    costs = solve(model)
    assert model.status == gp.ModelStatus.Integer
    # The best relaxed solution costs less, but not much.
    assert 0 < model.objective_value - min(costs) < 10
    assert Published(published, f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(cost, abs=0.01)
    m = model.container
    real = follow_water(data, m["flow"].toDict(), m["after"].toDict())
    assert real == pytest.approx(model.objective_value, abs=0.05)


def test_data():
    one, two = load("waternd1"), load("waternd2")
    assert one.water.to_list() == [40, 50]
    assert two.water.to_list() == [40, 50, 60, 70, 80]
    assert one.dirt.sum().to_list() == [2, 2.5]
    assert two.dirt.sum().to_list() == [6, 6.5, 5]
    assert one.limit.sum().to_list() == [50, 50]
    assert two.limit.sum().to_list() == [175, 175, 175]
    assert one.units.sum().to_list() == pytest.approx([29400, 1.0067])
    assert two.units.sum().to_list() == pytest.approx([38900, 1.0467])
    # Each unit removes 95% of one contaminant.
    for data in (one, two):
        assert data.removal.sum(axis=0).to_list() == [0.95] * len(data.units)
        assert data.removal.max(axis=1).to_list() == [0.95] * len(data.units)
