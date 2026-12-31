import gamspy as gp
import numpy as np
import pytest

from common import instances
from common.reference import Published
from or_library.p_hub.data_loader import HERE, Data, combine_nodes, load, read_network
from or_library.p_hub.gamspy_model import (
    build_model,
    build_multiple_allocation_model,
    get_hubs,
)

SOURCE = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/{}.txt, solutions"


def solve(model: gp.Model) -> gp.Model:
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def read_matrices(data: Data) -> tuple[np.ndarray, np.ndarray]:
    n = len(data.nodes)
    flows = data.flows["flow"].to_numpy().reshape(n, n)
    distances = data.distances["distance"].to_numpy().reshape(n, n)
    return flows, distances


def test_combined_nodes():
    # The file has an example with 20 nodes, made by the C program of the authors.
    path = instances.locate(HERE, "phub3")
    ours = combine_nodes(read_network(path, "APdata200"), 20)
    example = read_network(path, "20.3")
    assert ours.points == pytest.approx(example.points, abs=1e-5)
    assert ours.flows == pytest.approx(example.flows, abs=1e-5)
    assert ours.costs == example.costs == (3, 0.75, 2)


@pytest.mark.parametrize("name", ["phub3", "phub3-20", "phub3-x-2"])
def test_unknown_name(name):
    with pytest.raises(ValueError, match="phub3-20-4"):
        load(name)


@pytest.mark.parametrize("name", ["phub3-10-0", "phub3-10-10"])
def test_impossible_number_of_hubs(name):
    with pytest.raises(ValueError, match="between 1 and 9"):
        load(name)


@pytest.mark.parametrize("name", ["phub3-0-3", "phub3-12-3", "phub3-205-3"])
def test_impossible_size(name):
    with pytest.raises(ValueError, match="multiple of 5"):
        load(name)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("phub3-10-2", 167493.06),
        ("phub3-10-3", 136008.13),
        ("phub3-10-5", 91105.37),
        pytest.param("phub3-20-3", 151533.08, marks=pytest.mark.full_license),
        pytest.param("phub3-25-5", 123574.29, marks=pytest.mark.full_license),
        pytest.param("phub3-50-5", 132366.95, marks=pytest.mark.full_license),
    ],
)
def test_single_allocation(name, value):
    model = solve(build_model(name))
    reference = Published(value, SOURCE.format("phub3"))
    assert reference.matches(model.objective_value)

    # The hub of each node is enough to calculate the total cost, without GAMSPy.
    data = load(name)
    hubs = get_hubs(model)
    assert len(hubs) == data.p
    assert all(hub in nodes for hub, nodes in hubs.items())
    hub_of = {node: hub - 1 for hub, nodes in hubs.items() for node in nodes}
    assert sorted(node for nodes in hubs.values() for node in nodes) == data.nodes
    first = np.array([hub_of[node] for node in data.nodes])
    flows, distances = read_matrices(data)
    to_hub = distances[np.arange(len(first)), first]
    cost = (
        data.collection_cost * to_hub[:, None]
        + data.transfer_cost * distances[np.ix_(first, first)]
        + data.distribution_cost * to_hub[None, :]
    )
    assert reference.matches((flows * cost).sum())


@pytest.mark.full_license
@pytest.mark.parametrize(
    ("name", "value"),
    [
        # phub3 has the same network as phub2, and it is in the repository. So pipelines
        # can test this model too.
        ("phub3-10-2", 163603.94),
        pytest.param("phub2-10-2", 163603.94, marks=pytest.mark.download),
        pytest.param("phub2-20-3", 148048.30, marks=pytest.mark.download),
        pytest.param("phub2-25-5", 120581.99, marks=pytest.mark.download),
    ],
)
def test_multiple_allocation(name, value):
    model = solve(build_multiple_allocation_model(load(name)))
    reference = Published(value, SOURCE.format("phub2"))
    assert reference.matches(model.objective_value)

    # Once the hubs are known, each flow takes the cheapest way through one or two hubs.
    data = load(name)
    hub = model.container["hub"].toDict()
    hubs = [int(node) - 1 for node, level in hub.items() if level > 0.5]
    assert len(hubs) == data.p
    flows, distances = read_matrices(data)
    cost = (
        data.collection_cost * distances[:, None, hubs, None]
        + data.transfer_cost * distances[np.ix_(hubs, hubs)][None, None]
        + data.distribution_cost * distances[hubs].T[None, :, None, :]
    )
    assert reference.matches((flows * cost.min(axis=(2, 3))).sum())
