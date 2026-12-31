"""Strengthen roads so that hospitals can be reached after an earthquake."""

import sys

import gamspy as gp
import pandas as pd

from miplib.road_strengthening.data_loader import Data, load

# The links that each possible path still needs, and the length of the path
State = tuple[tuple[frozenset[int], float], ...]


def find_paths(links: pd.DataFrame, start: str, end: str) -> State:
    """Return the links and the length of all paths, the shortest one first."""
    paths, unfinished = [], [(start, (), frozenset([start]))]
    while unfinished:
        node, used, visited = unfinished.pop()
        if node == end:
            paths.append(
                (frozenset(used), round(links.loc[[*used], "length"].sum(), 2))
            )
            continue
        for link, one, two in links[["from", "to"]].itertuples():
            other = {one: two, two: one}.get(node)
            if other is not None and other not in visited:
                unfinished.append((other, (*used, link), visited | {other}))
    return tuple(sorted(paths, key=lambda path: path[1]))


def simplify(paths: State) -> State:
    """Leave out all paths that need the same links as a shorter one, or more."""
    needed = []
    for path, length in paths:
        if not any(shorter <= path for shorter, _ in needed):
            needed.append((path, length))
    return tuple(needed)


def make_diagram(paths: State, penalty: float) -> pd.DataFrame:
    """Return the decision diagram for the shortest path that survives.

    Each node asks if one link survives, and has a next node for both answers. A node
    without a link is an end, and its cost is the length of the path. Different answers
    can lead to the same node. The first row is the start.
    """
    start = simplify(paths)
    rows, unfinished = {}, [start]
    while unfinished:
        state = unfinished.pop()
        if state in rows:
            continue
        if not state or not state[0][0]:
            rows[state] = (0, state, state, state[0][1] if state else penalty)
            continue
        link = min(state[0][0])
        intact = simplify(tuple((path - {link}, length) for path, length in state))
        broken = tuple((path, length) for path, length in state if link not in path)
        rows[state] = (link, intact, broken, 0)
        unfinished += [intact, broken]
    number = {state: position for position, state in enumerate(rows)}
    return pd.DataFrame(
        [
            (link, number[intact], number[broken], cost)
            for link, intact, broken, cost in rows.values()
        ],
        columns=["link", "intact", "broken", "cost"],
    )


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    diagram = pd.concat(
        {
            name: make_diagram(find_paths(data.links, *pair), data.penalty)
            for name, pair in data.pairs.items()
        },
        names=["pair", "node"],
    ).reset_index()
    diagram["name"] = diagram["pair"] + ":" + diagram["node"].astype(str)
    asks = diagram[diagram["link"] > 0]

    # Sets
    e = gp.Set(m, "e", records=data.links.index.tolist(), description="links")
    v = gp.Set(m, "v", records=diagram["name"], description="nodes of the diagrams")
    w = gp.Alias(m, "w", v)
    start = gp.Set(
        m,
        "start",
        domain=v,
        records=diagram.loc[diagram["node"] == 0, "name"],
        description="first node of each diagram",
    )
    ask = gp.Set(
        m,
        "ask",
        domain=[v, e],
        records=asks[["name", "link"]],
        description="the node asks if this link survives",
    )
    intact = gp.Set(
        m,
        "intact",
        domain=[v, w],
        records=asks["name"]
        .to_frame()
        .assign(next=asks["pair"] + ":" + asks["intact"].astype(str)),
        description="next node if it does",
    )
    broken = gp.Set(
        m,
        "broken",
        domain=[v, w],
        records=asks["name"]
        .to_frame()
        .assign(next=asks["pair"] + ":" + asks["broken"].astype(str)),
        description="next node if it doesn't",
    )

    # Parameters
    cost = gp.Parameter(
        m,
        "cost",
        domain=e,
        records=data.links["cost"].reset_index(),
        description="cost to strengthen the link",
    )
    survival = gp.Parameter(
        m,
        "survival",
        domain=e,
        records=data.links["survival"].reset_index(),
        description="probability to survive without strengthening",
    )
    travel = gp.Parameter(
        m,
        "travel",
        domain=v,
        records=diagram[["name", "cost"]],
        description="travel cost at the end of the diagram",
    )

    # Variables
    strengthen = gp.Variable(
        m, "strengthen", type="binary", domain=e, description="1 for a stronger link"
    )
    reach = gp.Variable(
        m,
        "reach",
        type="positive",
        domain=v,
        description="probability to reach the node",
    )
    safe = gp.Variable(
        m,
        "safe",
        type="positive",
        domain=v,
        description="the same, but only if its link is strengthened, and 0 otherwise",
    )

    # Equations
    budget = gp.Equation(m, "budget", description="budget")
    budget[...] = gp.Sum(e, cost[e] * strengthen[e]) <= data.budget
    flow = gp.Equation(m, "flow", domain=v, description="how the node is reached")
    flow[v] = reach[v] == gp.Number(1).where[start[v]] + gp.Sum(
        gp.Domain(w, e).where[ask[w, e] & intact[w, v]],
        survival[e] * reach[w] + (1 - survival[e]) * safe[w],
    ) + gp.Sum(
        gp.Domain(w, e).where[ask[w, e] & broken[w, v]],
        (1 - survival[e]) * (reach[w] - safe[w]),
    )
    safe_most = gp.Equation(
        m, "safe_most", domain=v, description="not more than all the cases"
    )
    safe_most[v].where[gp.Sum(ask[v, e], 1)] = safe[v] <= reach[v]
    safe_link = gp.Equation(
        m, "safe_link", domain=[v, e], description="only for a strengthened link"
    )
    safe_link[ask[v, e]] = safe[v] <= strengthen[e]

    return gp.Model(
        m,
        "road_strengthening",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(v, travel[v] * reach[v]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    options = gp.Options(relative_optimality_gap=1e-6, time_limit=time_limit)
    model.solve(solver="CPLEX", options=options)


def main(name: str = "all") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Expected travel cost: {model.objective_value:.4f}")
    print(f"Lower bound: {model.objective_estimation:.4f}")
    strengthen = model.container["strengthen"].toDense()
    chosen = data.links[strengthen > 0.5]
    print(f"Strengthen the links {', '.join(map(str, chosen.index))}")
    print(f"Cost: {chosen['cost'].sum()} of {data.budget}")


if __name__ == "__main__":
    main(*sys.argv[1:])
