"""Water treatment network design: choose treatment units and the flows between them."""

import sys

import gamspy as gp

from minlplib.water_treatment_network_design.data_loader import Data, load


def build_model(data: Data, untreated: float = 0.5) -> gp.Model:
    """Build the model. It starts with this share of each stream untreated."""
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.streams.index, description="streams of waste water")
    j = gp.Set(m, "j", records=data.limit.index, description="contaminants")
    k = gp.Set(m, "k", records=data.units.index, description="treatment units")
    q = gp.Alias(m, "q", k)

    # Parameters
    def of_unit(name: str, description: str) -> gp.Parameter:
        records = data.units[name]
        return gp.Parameter(m, name, domain=k, records=records, description=description)

    least_flow = of_unit("least_flow", "through a unit that is built")
    operating_cost = of_unit("operating_cost", "for a flow of 1")
    investment_cost = of_unit("investment_cost", "for a flow of 1")
    water = gp.Parameter(
        m, "water", domain=i, records=data.streams["water"], description="flow"
    )
    contamination = gp.Parameter(
        m,
        "contamination",
        domain=[i, j],
        records=data.streams[data.limit.index].div(data.streams["water"], axis=0),
        uels_on_axes=True,
        description="amount for each unit of water",
    )
    removal = gp.Parameter(
        m,
        "removal",
        domain=[k, j],
        records=data.removal,
        uels_on_axes=True,
        description="share that the unit removes",
    )
    limit = gp.Parameter(
        m, "limit", domain=j, records=data.limit, description="flow out of the plant"
    )

    # Variables
    build = gp.Variable(
        m, "build", type="binary", domain=k, description="1 if the unit is built"
    )
    into = gp.Variable(
        m,
        "into",
        type="positive",
        domain=[i, k],
        description="flow from a stream to a unit",
    )
    away = gp.Variable(
        m,
        "away",
        type="positive",
        domain=i,
        description="flow from a stream that isn't treated",
    )
    between = gp.Variable(
        m,
        "between",
        type="positive",
        domain=[k, q],
        description="flow from one unit to another",
    )
    out = gp.Variable(
        m,
        "out",
        type="positive",
        domain=k,
        description="flow from a unit to the outlet",
    )
    through = gp.Variable(
        m, "through", type="positive", domain=k, description="flow through a unit"
    )
    dirt = gp.Variable(
        m,
        "dirt",
        type="positive",
        domain=[k, j],
        description="amount for each unit of water before the treatment",
    )
    # Mixing water doesn't make it dirtier than its dirtiest part.
    dirt.up[k, j] = gp.Smax(i, contamination[i, j])

    # Equations
    split_stream = gp.Equation(
        m, "split_stream", domain=i, description="all water goes somewhere"
    )
    split_stream[i] = gp.Sum(k, into[i, k]) + away[i] == water[i]
    arrive = gp.Equation(m, "arrive", domain=k, description="flows into the unit")
    arrive[k] = through[k] == gp.Sum(i, into[i, k]) + gp.Sum(q, between[q, k])
    leave = gp.Equation(m, "leave", domain=k, description="flows out of the unit")
    leave[k] = through[k] == gp.Sum(q, between[k, q]) + out[k]
    mix = gp.Equation(m, "mix", domain=[k, j], description="contaminants before a unit")
    mix[k, j] = (
        gp.Sum(i, contamination[i, j] * into[i, k])
        + gp.Sum(q, (1 - removal[q, j]) * dirt[q, j] * between[q, k])
        == dirt[k, j] * through[k]
    )
    clean_enough = gp.Equation(
        m, "clean_enough", domain=j, description="contaminants in the outlet"
    )
    clean_enough[j] = (
        gp.Sum(i, contamination[i, j] * away[i])
        + gp.Sum(k, (1 - removal[k, j]) * dirt[k, j] * out[k])
        <= limit[j]
    )
    need_flow = gp.Equation(m, "need_flow", domain=k, description="least flow")
    need_flow[k] = through[k] >= least_flow[k] * build[k]
    need_unit = gp.Equation(
        m, "need_unit", domain=k, description="only a unit that is built has a flow"
    )
    need_unit[k] = through[k] <= data.most_flow * build[k]

    # Start values: the rest of each stream is divided equally.
    build.l[k] = 1
    away.l[i] = untreated * water[i]
    into.l[i, k] = (1 - untreated) * water[i] / gp.Card(k)
    through.l[k] = gp.Sum(i, into.l[i, k])
    out.l[k] = through.l[k]
    dirt.l[k, j] = gp.Sum(i, contamination[i, j] * into.l[i, k]) / through.l[k]

    # Objective. The small number is there because the power has no slope at 0.
    size = gp.math.rpower(through[k] + 1e-9, data.exponent)
    return gp.Model(
        m,
        "water_treatment_network_design",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(k, operating_cost[k] * through[k] + investment_cost[k] * size),
    )


def solve(data: Data) -> gp.Model:
    """Solve from several start values, and return the best model."""
    models = [build_model(data, untreated) for untreated in (0.1, 0.5, 0.9)]
    for model in models:
        model.solve(options=gp.Options(relative_optimality_gap=0))
    solved = [model for model in models if model.status == gp.ModelStatus.Integer]
    return min(solved, key=lambda model: model.objective_value, default=models[0])


def main() -> None:
    model = solve(load())

    if model.status != gp.ModelStatus.Integer:
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:.2f}")
    for unit, flow in model.container["through"].toDict().items():
        if flow > 1e-6:
            print(f"unit {unit}: flow {flow:.2f}")


if __name__ == "__main__":
    main()
