"""p-hub median: choose hubs, and send all flow through them."""

import sys

import gamspy as gp

from or_library.p_hub.data_loader import Data, load


def build_single_allocation_model(data: Data) -> gp.Model:
    """Each node sends and receives all of its flow through one hub."""
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.nodes, description="nodes")
    j = gp.Alias(m, "j", i)
    k = gp.Alias(m, "k", i)  # k and l are nodes that can be hubs
    l = gp.Alias(m, "l", i)  # noqa: E741

    # Parameters
    flow = gp.Parameter(
        m,
        "flow",
        domain=[i, j],
        records=data.flows,
        description="flow from node i to node j",
    )
    distance = gp.Parameter(m, "distance", domain=[i, j], records=data.distances)
    sent = gp.Parameter(m, "sent", domain=i, description="total flow from node i")
    sent[i] = gp.Sum(j, flow[i, j])
    received = gp.Parameter(m, "received", domain=i, description="total flow to node i")
    received[i] = gp.Sum(j, flow[j, i])

    # Variables
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[i, k],
        description="1 if node i uses hub k, and assign[k, k] is 1 if k is a hub",
    )
    transfer = gp.Variable(
        m,
        "transfer",
        type="positive",
        domain=[i, k, l],
        description="flow that comes from node i and goes from hub k to hub l",
    )

    # Equations
    one_hub = gp.Equation(m, "one_hub", domain=i, description="each node uses one hub")
    one_hub[i] = gp.Sum(k, assign[i, k]) == 1
    only_hubs = gp.Equation(
        m, "only_hubs", domain=[i, k], description="nodes only use hubs"
    )
    only_hubs[i, k] = assign[i, k] <= assign[k, k]
    count_hubs = gp.Equation(m, "count_hubs", description="there are p hubs")
    count_hubs[...] = gp.Sum(k, assign[k, k]) == data.p
    balance = gp.Equation(
        m,
        "balance",
        domain=[i, k],
        description="what comes from i and enters the hubs at k also leaves them",
    )
    balance[i, k] = sent[i] * assign[i, k] + gp.Sum(l, transfer[i, l, k]) == gp.Sum(
        j, flow[i, j] * assign[j, k]
    ) + gp.Sum(l, transfer[i, k, l])

    # Objective
    node_cost = data.collection_cost * sent[i] + data.distribution_cost * received[i]
    total_cost = gp.Sum((i, k), distance[i, k] * node_cost * assign[i, k]) + gp.Sum(
        (i, k, l), data.transfer_cost * distance[k, l] * transfer[i, k, l]
    )

    return gp.Model(
        m,
        "single_allocation",
        equations=[one_hub, only_hubs, count_hubs, balance],
        problem="MIP",
        sense="min",
        objective=total_cost,
    )


def build_multiple_allocation_model(data: Data) -> gp.Model:
    """Each node can use several hubs."""
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.nodes, description="nodes")
    j = gp.Alias(m, "j", i)
    k = gp.Alias(m, "k", i)  # k and l are nodes that can be hubs
    l = gp.Alias(m, "l", i)  # noqa: E741

    # Parameters
    flow = gp.Parameter(
        m,
        "flow",
        domain=[i, j],
        records=data.flows,
        description="flow from node i to node j",
    )
    distance = gp.Parameter(m, "distance", domain=[i, j], records=data.distances)
    sent = gp.Parameter(m, "sent", domain=i, description="total flow from node i")
    sent[i] = gp.Sum(j, flow[i, j])

    # Variables
    hub = gp.Variable(
        m, "hub", type="binary", domain=k, description="1 if node k is a hub"
    )
    collect = gp.Variable(
        m,
        "collect",
        type="positive",
        domain=[i, k],
        description="flow from node i to hub k",
    )
    transfer = gp.Variable(
        m,
        "transfer",
        type="positive",
        domain=[i, k, l],
        description="flow that comes from node i and goes from hub k to hub l",
    )
    distribute = gp.Variable(
        m,
        "distribute",
        type="positive",
        domain=[i, l, j],
        description="flow that comes from node i and goes from hub l to node j",
    )

    # Equations
    count_hubs = gp.Equation(m, "count_hubs", description="there are p hubs")
    count_hubs[...] = gp.Sum(k, hub[k]) == data.p
    collect_all = gp.Equation(m, "collect_all", domain=i)
    collect_all[i] = gp.Sum(k, collect[i, k]) == sent[i]
    distribute_all = gp.Equation(m, "distribute_all", domain=[i, j])
    distribute_all[i, j] = gp.Sum(l, distribute[i, l, j]) == flow[i, j]
    balance = gp.Equation(
        m,
        "balance",
        domain=[i, k],
        description="what comes from i and enters the hubs at k also leaves them",
    )
    balance[i, k] = collect[i, k] + gp.Sum(l, transfer[i, l, k]) == gp.Sum(
        l, transfer[i, k, l]
    ) + gp.Sum(j, distribute[i, k, j])
    collect_at_hubs = gp.Equation(m, "collect_at_hubs", domain=[i, k])
    collect_at_hubs[i, k] = collect[i, k] <= sent[i] * hub[k]
    distribute_from_hubs = gp.Equation(m, "distribute_from_hubs", domain=[i, l, j])
    distribute_from_hubs[i, l, j] = distribute[i, l, j] <= flow[i, j] * hub[l]

    # Objective
    total_cost = (
        gp.Sum((i, k), data.collection_cost * distance[i, k] * collect[i, k])
        + gp.Sum((i, k, l), data.transfer_cost * distance[k, l] * transfer[i, k, l])
        + gp.Sum(
            (i, l, j), data.distribution_cost * distance[l, j] * distribute[i, l, j]
        )
    )

    return gp.Model(
        m,
        "multiple_allocation",
        equations=[
            count_hubs,
            collect_all,
            distribute_all,
            balance,
            collect_at_hubs,
            distribute_from_hubs,
        ],
        problem="MIP",
        sense="min",
        objective=total_cost,
    )


def build_model(name: str) -> gp.Model:
    """Build the model for a problem such as phub3-20-4.

    The published results for phub2 are for multiple allocation, and those for phub3 are
    for single allocation.
    """
    if name.startswith("phub2"):
        return build_multiple_allocation_model(load(name))
    return build_single_allocation_model(load(name))


def get_hubs(model: gp.Model) -> dict[int, list[int]]:
    """Return the hubs, each with the nodes that use it."""
    if model.name == "single_allocation":
        used = model.container["assign"].toDict()
    else:
        used = model.container["collect"].toDict()
    hubs = {}
    for (node, hub), level in used.items():
        if level > 1e-6:
            hubs.setdefault(int(hub), []).append(int(node))
    return dict(sorted(hubs.items()))


def main(name: str = "phub3-10-3") -> None:
    model = build_model(name)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:.2f}")
    for hub, nodes in get_hubs(model).items():
        print(f"Hub {hub} gets flow from nodes {', '.join(map(str, nodes))}")


if __name__ == "__main__":
    main(*sys.argv[1:])
