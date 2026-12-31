"""Delay-constrained routing: choose one path for each demand in a network."""

import sys

import gamspy as gp

from minlplib.delay_constrained_routing.data_loader import Data, load

# The delays are very small numbers, so the model has them in thousandths.
SCALE = 1000


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    k = gp.Set(m, "k", records=data.demands.index, description="demands")
    i = gp.Set(
        m, "i", records=data.paths["path"].unique(), description="number of the path"
    )
    e = gp.Set(m, "e", records=data.links.index, description="links")
    on_path = gp.Set(
        m,
        "on_path",
        domain=[k, i, e],
        records=data.paths.explode("links"),
        description="links on each path",
    )
    path = gp.Set(m, "path", domain=[k, i], description="paths that a demand can use")
    path[k, i] = gp.Sum(on_path[k, i, e], 1) > 0

    # Parameters
    capacity = gp.Parameter(m, "capacity", domain=e, records=data.links["capacity"])
    cost = gp.Parameter(
        m,
        "cost",
        domain=e,
        records=data.links["cost"],
        description="for each unit of traffic",
    )
    amount = gp.Parameter(
        m,
        "amount",
        domain=k,
        records=data.demands["amount"],
        description="traffic of the demand",
    )
    max_delay = gp.Parameter(
        m, "max_delay", domain=k, records=SCALE * data.demands["max_delay"]
    )
    longest = gp.Parameter(
        m,
        "longest",
        domain=[k, i],
        description="delay on the path if each demand used all its links at once",
    )
    most_traffic = gp.Sum(k.where[gp.Smax(on_path[k, i, e], 1) > 0], amount[k])
    least_spare = gp.Parameter(
        m, "least_spare", domain=e, description="capacity that is never used"
    )
    least_spare[e] = capacity[e] - most_traffic
    longest[path[k, i]] = gp.Sum(on_path[k, i, e], SCALE / least_spare[e])

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[k, i],
        description="1 if the demand uses this path",
    )
    spare = gp.Variable(
        m, "spare", type="positive", domain=e, description="capacity that isn't used"
    )
    delay = gp.Variable(m, "delay", type="positive", domain=e, description="on a link")

    # Equations
    choose_path = gp.Equation(m, "choose_path", domain=k)
    choose_path[k] = gp.Sum(path[k, i], use[k, i]) == 1
    set_spare = gp.Equation(
        m, "set_spare", domain=e, description="the traffic takes the other capacity"
    )
    set_spare[e] = spare[e] == capacity[e] - gp.Sum(
        on_path[k, i, e], amount[k] * use[k, i]
    )
    set_delay = gp.Equation(
        m, "set_delay", domain=e, description="more traffic makes a link slower"
    )
    set_delay[e] = delay[e] * spare[e] >= SCALE
    limit_delay = gp.Equation(
        m, "limit_delay", domain=[k, i], description="on the path that is used"
    )
    limit_delay[path[k, i]] = (
        gp.Sum(on_path[k, i, e], delay[e])
        <= longest[k, i] - (longest[k, i] - max_delay[k]) * use[k, i]
    )

    return gp.Model(
        m,
        "delay_constrained_routing",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(on_path[k, i, e], cost[e] * amount[k] * use[k, i]),
    )


def solve(model: gp.Model) -> None:
    options = gp.Options(relative_optimality_gap=0, threads=4)
    model.solve(solver="CPLEX", options=options)


def main() -> None:
    model = build_model(load())
    solve(model)

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No optimal solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:.5f}")
    use = model.container["use"].toDict()
    second = [k for (k, i), value in use.items() if i == "2" and value > 0.5]
    print(f"Demands on their second path: {', '.join(second)}")


if __name__ == "__main__":
    main()
