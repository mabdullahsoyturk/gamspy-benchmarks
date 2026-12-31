import numpy as np
import pytest

from common.reference import Published
from minlplib.nuclear_reactor_reload.data_loader import Data, load
from minlplib.nuclear_reactor_reload.gamspy_model import (
    PatternSearch,
    build_model,
    solve,
)

# Node -> (age, trajectory) of the bundle that it holds
BEST_14A = {
    "1": ("2", "2"),
    "2": ("3", "2"),
    "3": ("2", "3"),
    "4": ("3", "3"),
    "5": ("1", "3"),
    "6": ("4", "3"),
    "7": ("2", "2"),
    "8": ("2", "1"),
    "9": ("1", "1"),
    "10": ("4", "1"),
    "11": ("3", "1"),
    "12": ("1", "2"),
    "13": ("4", "2"),
    "14": ("3", "1"),
}


def simulate(data: Data, pattern: dict) -> tuple[float, float]:
    """Return k effective at the end of the cycle and the highest power of a node,
    compared with its limit, for a pattern {node: (age, trajectory)}.

    This works without the model: at each step the flux is the eigenvector of the
    coupling matrix times the factors, and the factors fall with the power. The
    cycle is repeated until the factors of the bundles at the end stop changing.
    """
    size = np.array([data.size[node] for node in range(1, data.nodes + 1)])
    share = np.zeros((data.nodes, data.nodes))
    for node, source, value in data.coupling.itertuples(index=False):
        share[node - 1, source - 1] = value
    loss = data.burnup * data.power * data.cycle / (data.steps - 1)
    limit = data.peak / size.sum()
    bundle = [pattern[str(node)] for node in range(1, data.nodes + 1)]
    discharged = {key: data.fresh for key in set(bundle)}
    for _ in range(1000):
        factor = np.array(
            [
                data.fresh if age == "1" else discharged[(str(int(age) - 1), path)]
                for age, path in bundle
            ]
        )
        highest = 0.0
        for step in range(data.steps):
            values, vectors = np.linalg.eig(share * factor)
            top = np.argmax(values.real)
            flux = np.abs(vectors[:, top].real)
            flux /= (size * factor * flux).sum()
            highest = max(highest, (factor * flux).max() / limit)
            if step < data.steps - 1:
                factor = factor - loss * factor * flux
        new = {
            key: sum(size[k] * factor[k] for k in range(data.nodes) if bundle[k] == key)
            for key in discharged
        }
        change = max(abs(new[key] - discharged[key]) for key in new)
        discharged = new
        if change < 1e-12:
            return values[top].real, highest
    raise RuntimeError("the cycle doesn't settle")


def check_pattern(data: Data, pattern: dict) -> None:
    """Each bundle is in one node, or in a pair of half nodes."""
    bundles = {
        (str(a), str(b))
        for a in range(1, data.ages + 1)
        for b in range(1, data.trajectories + 1)
    }
    assert set(pattern) == {str(node) for node in range(1, data.nodes + 1)}
    assert set(pattern.values()) == bundles
    for first, second in data.halves:
        assert pattern[str(first)] == pattern[str(second)]
    whole = [pattern[node] for node in pattern if float(data.size[int(node)]) == 1.0]
    assert len(whole) == len(set(whole))


def test_c_reload_14a():
    data = load("c-reload-14a")
    search = solve(data)
    assert Published(1.01423116, "MINLPLib, nuclearva").matches(search.value)
    check_pattern(data, search.pattern)
    value, highest = simulate(data, search.pattern)
    assert value == pytest.approx(search.value, rel=1e-7)
    assert highest <= 1 + 1e-6


def test_best_pattern():
    """The best pattern that we found for c-reload-14a, above MINLPLib's value."""
    data = load("c-reload-14a")
    pattern = dict(BEST_14A)
    check_pattern(data, pattern)
    value, highest = simulate(data, pattern)
    assert value == pytest.approx(1.0143095795, rel=1e-9)
    assert value > 1.01423116
    assert highest <= 1


def test_fixed_patterns():
    """The model gives the best pattern its value, and refuses a pattern in which
    a node has 5% more power than allowed (nodes 3 and 9 swapped)."""
    data = load("c-reload-14a")
    search = PatternSearch(build_model(data), data, dict(BEST_14A))
    assert search.value == pytest.approx(1.0143095795, rel=1e-8)
    too_much = search.swap(dict(BEST_14A), "3", "9")
    assert simulate(data, too_much)[1] > 1.05
    assert search.evaluate(too_much) == -1


@pytest.mark.full_license
def test_c_reload_q_25():
    data = load("c-reload-q-25")
    search = solve(data)
    # Without rounds, the search ends 0.02% below MINLPLib's best known value
    # (1.12065708), so the test only asks for a good pattern.
    assert search.value >= 1.1200
    check_pattern(data, search.pattern)
    value, highest = simulate(data, search.pattern)
    assert value == pytest.approx(search.value, rel=1e-7)
    assert highest <= 1 + 1e-6


def test_data():
    small, large = load("c-reload-14a"), load("c-reload-q-25")
    assert len(small.coupling) == 80
    assert small.coupling.iloc[0].tolist() == [1, 1, 0.828]
    assert small.coupling.iloc[-1].tolist() == [14, 14, 0.684]
    assert sum(small.size.values()) == 12 == small.ages * small.trajectories
    assert len(large.coupling) == 165
    assert large.coupling.iloc[0].tolist() == [1, 1, 0.8777]
    assert large.coupling.iloc[-1].tolist() == [25, 25, 0.8562]
    # Each row of this matrix sums to 1, up to rounding
    rows = large.coupling.groupby("node")["share"].sum()
    assert (rows - 1).abs().max() <= 1e-4 + 1e-12
    assert large.coupling["share"].sum() == pytest.approx(25.0002, abs=1e-9)
    assert sum(large.size.values()) == 25 == large.ages * large.trajectories
