import gamspy as gp
import pytest

from common.reference import Published
from minlplib.delay_constrained_routing.data_loader import load
from minlplib.delay_constrained_routing.gamspy_model import build_model, solve


@pytest.mark.full_license
def test_delay_constrained_routing():
    data = load()
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(146.62557, "MINLPLib, routingdelay_bigm")
    assert reference.matches(model.objective_value)
    assert model.objective_value == pytest.approx(146.62557, abs=1e-5)

    # Send the traffic over the chosen paths and measure the delays.
    links = {(row.demand, row.path): row.links for row in data.paths.itertuples()}
    use = model.container["use"].toDict()
    chosen = {k: links[k, i] for (k, i), value in use.items() if value > 0.5}
    assert list(chosen) == [str(k) for k in data.demands.index]
    traffic = dict.fromkeys(map(str, data.links.index), 0)
    for k, path in chosen.items():
        for link in path:
            traffic[link] += data.demands.loc[int(k), "amount"]
    free = {e: data.links.loc[int(e), "capacity"] - traffic[e] for e in traffic}
    assert min(free.values()) > 0
    for k, path in chosen.items():
        delay = sum(1 / free[link] for link in path)
        assert delay <= data.demands.loc[int(k), "max_delay"] + 1e-6
    cost = sum(data.links.loc[int(e), "cost"] * value for e, value in traffic.items())
    assert cost == pytest.approx(model.objective_value)


def test_two_demands():
    # Two demands with the same direct link. Together, they make it too slow, so the
    # one with less traffic takes the expensive way.
    data = load()
    small = type(data)(
        links=data.links.iloc[:3].assign(capacity=[10, 100, 100], cost=[1, 2, 2]),
        demands=data.demands.iloc[:2].assign(amount=[3, 4], max_delay=[0.2, 0.2]),
        paths=data.paths.iloc[:4].assign(
            demand=["1", "1", "2", "2"],
            path=["1", "2", "1", "2"],
            links=[["1"], ["2", "3"], ["1"], ["2", "3"]],
        ),
    )
    model = build_model(small)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == pytest.approx(4 * 1 + 3 * (2 + 2))


def test_data():
    data = load()
    assert data.links.index.to_list() == list(range(1, 332))
    assert data.demands.index.to_list() == list(range(1, 201))
    assert len(data.paths) == 396
    assert data.paths["links"].str.len().sum() == 1827
    # The sums of the numbers in the source file
    assert data.links["capacity"].sum() == pytest.approx(55208.4)
    assert data.links["cost"].sum() == pytest.approx(9.2014)
    assert data.demands["amount"].sum() == pytest.approx(542.7)
    assert data.demands["max_delay"].sum() == pytest.approx(32.120505)
