import gamspy as gp
import pytest

from common.reference import Published
from minlplib.pooling.data_loader import Data, load
from minlplib.pooling.gamspy_model import STARTS, choose_starts, solve_from

PROFITS = {
    "haverly1": 400,
    "haverly2": 600,
    "haverly3": 750,
    "foulds2": 1100,
    "foulds3": 8,
    "foulds4": 8,
    "foulds5": 8,
    "bental4": 450,
    "bental5": 3500,
    "rt2": 4391.8258928,
    "adhya1": 549.80305,
    "adhya2": 549.80305,
    "adhya3": 561.044687,
    "adhya4": 877.64574,
}


@pytest.mark.parametrize(("name", "profit"), PROFITS.items())
def test_pooling(name: str, profit: float):
    # Many starts end in worse plans. Stop at the first one that doesn't.
    data = load(name)
    reference = Published(profit, f"MINLPLib, pooling_{name}pq")
    for start in choose_starts(data, 3 * STARTS):
        model = solve_from(data, start)
        if model and reference.matches(model.objective_value):
            break
    assert model
    assert reference.matches(model.objective_value)
    assert _check(data, model) == pytest.approx(model.objective_value, abs=1e-4)


def _check(data: Data, model: gp.Model) -> float:
    """Follow each amount from material to product, and return the profit."""
    share, flow, straight = (
        model.container[name].toDict() for name in ("share", "flow", "straight")
    )
    tolerance = 1e-5
    amounts = {}
    for material, pool in data.material_to_pool:
        assert share[material, pool] >= -tolerance
        for (start, product), limit in data.pool_to_product.items():
            if start == pool:
                assert -tolerance <= flow[pool, product] <= limit + tolerance
                amounts[material, pool, product] = (
                    share[material, pool] * flow[pool, product]
                )
    for (material, product), limit in data.material_to_product.items():
        assert -tolerance <= straight[material, product] <= limit + tolerance
        amounts[material, "", product] = straight[material, product]

    for pool, size in data.pools.items():
        parts = [share[link] for link in data.material_to_pool if link[1] == pool]
        assert sum(parts) == pytest.approx(1)
        assert sum(v for key, v in amounts.items() if key[1] == pool) <= size + 1e-4
    for material, row in data.materials.iterrows():
        used = sum(v for key, v in amounts.items() if key[0] == material)
        assert used <= row["most"] + 1e-4

    profit = 0.0
    for product, row in data.products.iterrows():
        parts = {key: v for key, v in amounts.items() if key[2] == product}
        total = sum(parts.values())
        assert row["least"] - 1e-4 <= total <= row["most"] + 1e-4
        profit += row["price"] * total
        for quality in data.material_qualities:
            content = sum(
                v * data.material_qualities.loc[key[0], quality]
                for key, v in parts.items()
            )
            assert (
                content <= data.highest_qualities.loc[product, quality] * total + 1e-3
            )
            assert content >= data.lowest_qualities.loc[product, quality] * total - 1e-3
    return profit - sum(
        v * data.materials.loc[key[0], "price"] for key, v in amounts.items()
    )
