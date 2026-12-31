"""Lake levels: keep five connected lakes close to their targets."""

import sys

import gamspy as gp

from minlplib.lake_levels.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    t = gp.Set(m, "t", records=data.inflow.index, description="periods, in a circle")
    k = gp.Set(
        m,
        "k",
        records=data.inflow.columns,
        description="lakes, in the direction of the water",
    )

    # Parameters
    def table(name: str, records: object, description: str) -> gp.Parameter:
        return gp.Parameter(
            m,
            name,
            domain=[t, k],
            records=records,
            uels_on_axes=True,
            description=description,
        )

    storage_target = table("storage_target", data.storage_target, "wanted storage")
    outflow_target = table("outflow_target", data.outflow_target, "wanted outflow")
    inflow = table("inflow", data.inflow, "change of the water from outside")

    # Variables
    storage = gp.Variable(m, "storage", domain=[t, k], description="water in the lake")
    outflow = gp.Variable(m, "outflow", domain=[t, k], description="to the next lake")
    storage.l[t, k] = storage_target[t, k]
    outflow.l[t, k] = outflow_target[t, k]

    # Equations
    balance = gp.Equation(
        m, "balance", domain=[t, k], description="how the storage changes"
    )
    balance[t, k] = storage[t.lead(1, "circular"), k] == (
        storage[t, k] + inflow[t, k] + outflow[t, k.lag(1)] - outflow[t, k]
    )

    # The outflow of these lakes can't be controlled, it depends on their levels.
    level_2, level_3, level_4 = (
        storage[t, lake] / area for lake, area in data.area.items()
    )
    flow_2 = gp.Equation(m, "flow_2", domain=t, description="outflow of lake 2")
    flow_2[t] = outflow[t, "lake-2"] == 0.0841168 * gp.math.sqr(
        (level_2 + level_3) / 2 - 543.4
    ) * gp.math.sqrt(level_2 - level_3)
    flow_3 = gp.Equation(m, "flow_3", domain=t, description="outflow of lake 3")
    flow_3[t] = outflow[t, "lake-3"] == 0.1280849 * gp.math.sqr(
        level_3 - 543.4
    ) * gp.math.sqrt(level_3 - level_4)
    flow_4 = gp.Equation(m, "flow_4", domain=t, description="outflow of lake 4")
    flow_4[t] = outflow[t, "lake-4"] == 0.2605 * (level_4 - 550.11) ** 2.2

    # Objective, in thousands
    distance = gp.Sum(
        [t, k],
        gp.math.sqr(storage[t, k] - storage_target[t, k])
        + gp.math.sqr(outflow[t, k] - outflow_target[t, k]),
    )
    return gp.Model(
        m,
        "lake_levels",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=distance / 1000,
    )


def main() -> None:
    model = build_model(load(corrected="corrected" in sys.argv[1:]))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Sum of squared distances, in thousands: {model.objective_value:.4f}")
    for name in ("storage", "outflow"):
        print(f"{name.capitalize()}:")
        print(model.container[name].pivot().round(1).to_string())


if __name__ == "__main__":
    main()
