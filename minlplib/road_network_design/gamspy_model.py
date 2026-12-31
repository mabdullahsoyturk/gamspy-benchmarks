"""Road network design: choose the capacity of roads and the routes of all trips."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.road_network_design.data_loader import Data, load


def build_models(data: Data) -> tuple[gp.Model, gp.Model]:
    """Build a linear model that only has travel costs, and the full model."""
    m = gp.Container()
    roads, trips = data.roads, data.trips
    back = roads.rename(columns={"from": "to", "to": "from"})
    directions = pd.concat([roads, back]).set_index(["from", "to"])

    # Sets
    i = gp.Set(
        m,
        "i",
        records=sorted(set(roads["from"]) | set(roads["to"])),
        description="places",
    )
    j = gp.Alias(m, "j", i)
    k = gp.Set(m, "k", records=trips.index, description="trips")
    road = gp.Set(
        m,
        "road",
        domain=[i, j],
        records=directions.index.to_frame(),
        description="one direction of a road",
    )

    # Parameters
    length = gp.Parameter(
        m,
        "length",
        domain=[i, j],
        records=directions["length"],
        description="of a road",
    )
    share = gp.Parameter(
        m,
        "share",
        domain=[i, j],
        records=directions["investment_share"],
        description="part of the usual cost of capacity",
    )
    leaving = trips.reset_index()[["index", "from", "traffic"]]
    arriving = trips.reset_index()[["index", "to", "traffic"]]
    start = gp.Parameter(
        m, "start", domain=[k, i], records=leaving, description="traffic that starts"
    )
    end = gp.Parameter(
        m, "end", domain=[k, i], records=arriving, description="traffic that ends"
    )

    # Variables
    traffic = gp.Variable(
        m,
        "traffic",
        type="positive",
        domain=[k, i, j],
        description="of a trip on a road",
    )
    capacity = gp.Variable(m, "capacity", domain=[i, j], description="of a road")
    traffic.fx[k, i, j].where[~road[i, j]] = 0
    capacity.lo[i, j] = data.least_capacity

    # Equations
    balance = gp.Equation(
        m, "balance", domain=[k, i], description="what arrives or starts also leaves"
    )
    balance[k, i] = (
        gp.Sum(road[j, i], traffic[k, j, i]) + start[k, i]
        == gp.Sum(road[i, j], traffic[k, i, j]) + end[k, i]
    )

    # Objective
    total = gp.Sum(k, traffic[k, i, j])
    building = data.investment * share[i, j] * gp.math.sqrt(capacity[i, j])
    travel = data.travel * total
    congestion = data.congestion * total * gp.math.sqr(total / capacity[i, j])
    routes = gp.Model(
        m,
        "routes",
        equations=[balance],
        problem=gp.Problem.LP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(road[i, j], length[i, j] * travel),
    )
    network = gp.Model(
        m,
        "road_network_design",
        equations=[balance],
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(road[i, j], length[i, j] * (building + travel + congestion)),
    )
    return routes, network


def solve(data: Data) -> gp.Model:
    """Find the shortest routes, and start the full model from them."""
    routes, network = build_models(data)
    routes.solve()
    if routes.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No routes found: {routes.status.name}")

    # For a given traffic, this capacity is the best one.
    m = network.container
    k, i, j, road = m["k"], m["i"], m["j"], m["road"]
    traffic, capacity, share = m["traffic"], m["capacity"], m["share"]
    ratio = 4 * data.congestion / data.investment
    capacity.l[road[i, j]] = gp.math.Max(
        data.least_capacity,
        (ratio / share[i, j] * gp.Sum(k, traffic.l[k, i, j]) ** 3) ** 0.4,
    )
    network.solve()
    # The solver for this type of model finds local optima.
    if network.status not in (
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.OptimalGlobal,
    ):
        sys.exit(f"No solution found: {network.status.name}")
    return network


def main() -> None:
    model = solve(load())
    print(f"Cost: {model.objective_value:,.2f}")
    traffic = model.container["traffic"].toDict()
    capacity = model.container["capacity"].toDict()
    total: dict[tuple[str, str], float] = {}
    for (_, start, end), amount in traffic.items():
        total[start, end] = total.get((start, end), 0) + amount
    for (start, end), amount in total.items():
        if amount > 0.5:
            print(
                f"{start} to {end}: traffic {amount:,.0f}, "
                f"capacity {capacity[start, end]:,.0f}"
            )


if __name__ == "__main__":
    main()
