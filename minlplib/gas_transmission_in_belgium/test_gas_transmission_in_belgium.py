import gamspy as gp
import pytest

from common.reference import Published
from minlplib.gas_transmission_in_belgium.data_loader import Data, load
from minlplib.gas_transmission_in_belgium.gamspy_model import (
    build_model,
    compute_capacity,
)


def test_gas_transmission_in_belgium():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    assert Published(89.08584, "MINLPLib, gastrans").matches(model.objective_value)

    # No solution can be cheaper, because pressures can only make it more expensive.
    assert model.objective_value == pytest.approx(_cheapest_supply(data))
    _check(data, model)


def _cheapest_supply(data: Data) -> float:
    """Cover the total demand with the cheapest gas, without looking at the pipes."""
    towns = data.towns
    needed = -towns.loc[towns["most_supply"] < 0, "most_supply"].sum()
    needed -= towns["least_supply"].clip(lower=0).sum()
    sellers = towns[towns["most_supply"] > 0].sort_values("price")
    cost = (sellers["least_supply"] * sellers["price"]).sum()
    for town in sellers.itertuples():
        amount = min(needed, town.most_supply - town.least_supply)
        needed -= amount
        cost += amount * town.price
    assert needed == pytest.approx(0)
    return cost


def _check(data: Data, model: gp.Model) -> None:
    supply, square, flow = (
        model.container[name].toDict() for name in ("supply", "square", "flow")
    )
    rest = dict(supply)
    capacity = compute_capacity(data)
    for pipe, row in data.pipes.iterrows():
        amount = flow[str(pipe)]
        rest[row["start"]] -= amount
        rest[row["end"]] += amount
        drop = square[row["start"]] - square[row["end"]]
        if row["compressor"]:
            assert amount >= 0
            assert amount**2 + capacity[pipe] * drop <= 1e-5
        else:
            assert amount * abs(amount) == pytest.approx(
                capacity[pipe] * drop, abs=1e-5
            )
    for town, row in data.towns.iterrows():
        assert rest[town] == pytest.approx(0, abs=1e-6)
        assert row["least_supply"] - 1e-6 <= supply[town] <= row["most_supply"] + 1e-6
        assert row["least_pressure"] ** 2 - 1e-6 <= square[town]
        assert square[town] <= row["most_pressure"] ** 2 + 1e-6
