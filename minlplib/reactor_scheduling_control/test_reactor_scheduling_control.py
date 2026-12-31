import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Published
from minlplib.reactor_scheduling_control.data_loader import Data, load
from minlplib.reactor_scheduling_control.gamspy_model import solve


def follow_change(
    data: Data, start: float, flows: np.ndarray, time: float
) -> np.ndarray:
    """Follow the concentration in very small steps (Runge-Kutta).

    In each part of the change, the flow is the parabola through its three points.
    Return the concentration at these points.
    """
    points = np.array(data.points)
    c = start
    result = np.zeros_like(flows)
    for part, values in enumerate(flows):
        parabola = np.polynomial.Polynomial.fit(points, values, 2)

        def speed(place: float, c: float, flow=parabola) -> float:
            change = flow(place) * (data.feed - c) / data.volume
            return change - data.reaction_rate * c**3

        place = 0
        for number, goal in enumerate(points):
            step = (goal - place) / 20
            hours = step * time / data.elements
            for _ in range(20):
                k1 = speed(place, c)
                k2 = speed(place + step / 2, c + hours / 2 * k1)
                k3 = speed(place + step / 2, c + hours / 2 * k2)
                k4 = speed(place + step, c + hours * k3)
                c += hours / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
                place += step
            result[part, number] = c
    return result


def test_reactor_scheduling_control():
    data = load()
    model, profits = solve(data)
    assert model.status == gp.ModelStatus.OptimalLocal
    reference = Published(7888.565553, "MINLPLib, case_1scv2")
    assert reference.matches(model.objective_value)
    assert model.objective_value == pytest.approx(7888.565553, abs=0.001)

    # The source reports the same three best orders.
    assert len(profits) == 24
    assert profits.min() > 0
    best = profits.nlargest(3)
    assert best.index.to_list() == ["AEDCB", "ADECB", "AECDB"]
    assert best.to_list() == pytest.approx([7888.57, 7791.24, 6821.54], abs=0.01)

    m = model.container
    cycle = m["cycle"].toValue()
    duration, change_time = m["duration"].toDict(), m["change_time"].toDict()
    assert sum(duration.values()) + sum(change_time.values()) <= cycle + 1e-6
    q, c = (
        pd.Series(m[name].toDict()).unstack([1, 2]).reindex(columns=columns(data))
        for name in ("q", "c")
    )
    profit = 0
    for i, j in zip("AEDCB", "EDCBA", strict=True):
        now, after = data.products.loc[i], data.products.loc[j]
        made = now["flow"] * (data.feed - now["concentration"]) * duration[i]
        assert made >= now["demand"] * cycle - 1e-4
        profit += now["price"] * made / cycle
        # The stock grows while the product is made, and is sold all the time.
        highest = made - made / cycle * duration[i]
        profit -= now["storage_cost"] * highest / 2

        time = change_time[i]
        assert time >= data.min_change - 1e-9
        flows = q.loc[i].to_numpy().reshape(data.elements, 3)
        levels = c.loc[i].to_numpy().reshape(data.elements, 3)
        assert flows.min() >= 0
        assert flows.max() <= data.max_flow + 1e-6
        assert flows[0, 0] == pytest.approx(now["flow"])
        assert flows[-1, -1] == pytest.approx(after["flow"])
        assert levels[-1, -1] == pytest.approx(after["concentration"])
        followed = follow_change(data, now["concentration"], flows, time)
        assert followed == pytest.approx(levels, abs=2e-3)

        # Weights of the points for the integral over a part, from three equations
        points = np.array(data.points)
        powers = np.vander(points, 3, increasing=True).T
        weights = np.linalg.solve(powers, [1, 1 / 2, 1 / 3])
        hours = time / data.elements * (np.arange(data.elements)[:, None] + points)
        distance = (levels - after["concentration"]) ** 2 + (flows - after["flow"]) ** 2
        total = (hours * distance * weights).sum() / data.elements
        profit -= data.change_cost * total / cycle
    assert profit == pytest.approx(model.objective_value, abs=0.01)


def columns(data: Data) -> list[tuple[str, str]]:
    return [(str(e), str(p)) for e in range(1, data.elements + 1) for p in (1, 2, 3)]


def test_data():
    data = load()
    assert data.products.to_dict("list") == {
        "demand": [3, 8, 10, 10, 10],
        "price": [200, 150, 130, 125, 120],
        "storage_cost": [1, 1.5, 1.8, 2, 1.7],
        "flow": [10, 100, 400, 1000, 2500],
        "concentration": [0.0967, 0.2, 0.3032, 0.393, 0.5],
    }
    # When a product is made, the reactor doesn't change.
    for _, product in data.products.iterrows():
        added = product["flow"] * (data.feed - product["concentration"]) / data.volume
        used = data.reaction_rate * product["concentration"] ** 3
        assert added == pytest.approx(used, rel=0.03)
    # The integral up to a point is exact for 1, x and x^2.
    weights, points = np.array(data.weights), np.array(data.points)
    for power in range(3):
        integral = points**power @ weights
        assert integral == pytest.approx(points ** (power + 1) / (power + 1))
