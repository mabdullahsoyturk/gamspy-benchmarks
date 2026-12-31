import gamspy as gp
import pytest

from common.reference import Published
from minlplib.trim_loss_minimization.data_loader import Data, load
from minlplib.trim_loss_minimization.gamspy_model import (
    build_model,
    build_pattern_model,
    list_patterns,
)

COSTS = {
    "tln2": 5.3,
    "tln4": 8.3,
    "tln5": 10.3,
    "tln6": 15.3,
    "tln7": 15.0,
    "tln12": 90.5,
}


@pytest.mark.parametrize(("name", "cost"), COSTS.items())
def test_patterns(name: str, cost: float):
    data = load(name)
    model = build_pattern_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(cost, f"MINLPLib, {name}").matches(model.objective_value)

    patterns = list_patterns(data)
    assert patterns.sum(axis=1).max() <= data.most_rolls
    repeats = model.container["repeats"].toDict()
    chosen = [
        (list(patterns.loc[int(number)]), round(count))
        for number, count in repeats.items()
        if count > 0.5
    ]
    check_cost(data, chosen, model.objective_value)


@pytest.mark.global_solver
@pytest.mark.parametrize("solver", ["BARON", "SCIP"])
def test_direct_model(solver: str):
    data = load("tln4")
    model = build_model(data)
    model.solve(solver=solver, options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(COSTS["tln4"], "MINLPLib, tln4").matches(model.objective_value)

    cut = model.container["cut"].toDict()
    chosen = [
        ([round(cut[product, number]) for product in data.products.index], round(count))
        for number, count in model.container["repeats"].toDict().items()
        if count > 0.5
    ]
    check_cost(data, chosen, model.objective_value)


def check_cost(data: Data, chosen: list[tuple[list[int], int]], cost: float) -> None:
    """Cut the large rolls with the chosen patterns, and add up the cost."""
    made = [0] * len(data.products)
    for pattern, repeats in chosen:
        width = sum(
            count * width
            for count, width in zip(pattern, data.products["width"], strict=True)
        )
        assert data.raw_width - data.most_waste <= width <= data.raw_width
        assert sum(pattern) <= data.most_rolls
        assert repeats <= data.most_repeats
        made = [
            total + repeats * count for total, count in zip(made, pattern, strict=True)
        ]
    assert all(
        total >= ordered
        for total, ordered in zip(made, data.products["ordered"], strict=True)
    )
    assert len(chosen) <= len(data.products)
    rolls = sum(repeats for _, repeats in chosen)
    setups = sum(number / 10 for number in range(1, len(chosen) + 1))
    assert cost == pytest.approx(rolls + setups)
