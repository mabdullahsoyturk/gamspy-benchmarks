"""Shared protection network: choose two separate paths for each demand.

The backup path is only used when a link of the working path fails. Only one link
fails at a time, so backup paths can share capacity.
"""

import itertools
import sys

import gamspy as gp
import pandas as pd

from minlplib.shared_protection_network.data_loader import Data, load


def find_paths(data: Data, start: str, end: str) -> list[list[str]]:
    """List all paths between two nodes that visit no node twice."""
    neighbors = {}
    for a, b in data.links[["start", "end"]].itertuples(index=False):
        neighbors.setdefault(a, []).append(b)
        neighbors.setdefault(b, []).append(a)
    paths = []
    unfinished = [[start]]
    while unfinished:
        path = unfinished.pop()
        if path[-1] == end:
            paths.append(path)
        else:
            more = [node for node in neighbors[path[-1]] if node not in path]
            unfinished += [[*path, node] for node in more]
    return paths


def find_options(data: Data) -> pd.DataFrame:
    """List the pairs of a working path and a backup path without a common link."""
    rows = []
    for demand, (start, end) in data.demands[["start", "end"]].iterrows():
        paths = find_paths(data, start, end)
        links = [{frozenset(x) for x in itertools.pairwise(path)} for path in paths]
        for one, two in itertools.permutations(range(len(paths)), 2):
            if not links[one] & links[two]:
                rows.append((demand, paths[one], paths[two]))
    return pd.DataFrame(rows, columns=["demand", "working", "backup"])


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    options = find_options(data)
    links = data.links["start"] + "-" + data.links["end"]
    opposite = data.links["end"] + "-" + data.links["start"]
    arcs = [*links, *opposite]
    link_of = dict(zip(arcs, [*links] * 2, strict=True))

    # Sets
    q = gp.Set(m, "q", records=data.demands.index, description="demands")
    a = gp.Set(m, "a", records=arcs, description="directions of the links")
    e = gp.Set(m, "e", records=links, description="links")
    o = gp.Set(m, "o", records=options.index, description="pairs of paths")
    of_demand = gp.Set(
        m, "of_demand", domain=[o, q], records=list(options["demand"].items())
    )
    working, backup = (
        gp.Set(
            m,
            name,
            domain=[o, a],
            records=[
                (option, f"{x}-{y}")
                for option, path in options[name].items()
                for x, y in itertools.pairwise(path)
            ],
            description=f"the {name} path uses this direction",
        )
        for name in ("working", "backup")
    )
    broken = gp.Set(
        m,
        "broken",
        domain=[o, e],
        records=[
            (option, link_of[f"{x}-{y}"])
            for option, path in options["working"].items()
            for x, y in itertools.pairwise(path)
        ],
        description="the working path is broken if this link fails",
    )

    # Parameters
    amount = gp.Parameter(m, "amount", domain=q, records=data.demands["amount"])
    traffic = gp.Parameter(m, "traffic", domain=o, description="amount of the demand")
    traffic[o] = gp.Sum(of_demand[o, q], amount[q])
    cost = gp.Parameter(
        m,
        "cost",
        domain=a,
        records=list(zip(arcs, [*data.links["cost"]] * 2, strict=True)),
        description="of a unit of capacity",
    )

    # Variables
    choose = gp.Variable(
        m, "choose", type="binary", domain=o, description="1 if the paths are used"
    )
    capacity = gp.Variable(m, "capacity", type="positive", domain=a)

    # Equations
    one_pair = gp.Equation(m, "one_pair", domain=q, description="for each demand")
    one_pair[q] = gp.Sum(of_demand[o, q], choose[o]) == 1
    enough = gp.Equation(
        m, "enough", domain=[a, e], description="capacity if a link fails"
    )
    enough[a, e] = (
        gp.Sum(working[o, a], traffic[o] * choose[o])
        + gp.Sum(backup[o, a].where[broken[o, e]], traffic[o] * choose[o])
        <= capacity[a]
    )

    return gp.Model(
        m,
        "shared_protection_network",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(a, cost[a] * capacity[a]),
    )


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve(options=gp.Options(relative_optimality_gap=0, threads=4))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:,.0f}")
    options = find_options(data)
    for option, chosen in model.container["choose"].toDict().items():
        if chosen > 0.5:
            demand, working, backup = options.loc[int(option)]
            print(f"demand {demand}: {'-'.join(working)}, backup {'-'.join(backup)}")


if __name__ == "__main__":
    main()
