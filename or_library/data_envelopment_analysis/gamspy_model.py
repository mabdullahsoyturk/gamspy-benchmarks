"""Data envelopment analysis: how efficient is each unit, compared to the others?"""

import sys

import gamspy as gp
import pandas as pd

from or_library.data_envelopment_analysis.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    """Return the model for one unit. The function evaluate sets its data."""
    m = gp.Container()

    # Sets
    u = gp.Set(m, "u", records=data.inputs["unit"].unique(), description="units")
    i = gp.Set(m, "i", records=data.inputs["measure"].unique(), description="inputs")
    o = gp.Set(m, "o", records=data.outputs["measure"].unique(), description="outputs")

    # Parameters
    used = gp.Parameter(
        m, "used", domain=[u, i], records=data.inputs, description="input of a unit"
    )
    made = gp.Parameter(
        m, "made", domain=[u, o], records=data.outputs, description="output of a unit"
    )
    own_used = gp.Parameter(
        m, "own_used", domain=i, description="input of the evaluated unit"
    )
    own_made = gp.Parameter(
        m, "own_made", domain=o, description="output of the evaluated unit"
    )

    # Variables
    input_weight = gp.Variable(
        m, "input_weight", type="positive", domain=i, description="weight of an input"
    )
    output_weight = gp.Variable(
        m, "output_weight", type="positive", domain=o, description="weight of an output"
    )

    # Equations
    scale = gp.Equation(
        m, "scale", description="the inputs of the evaluated unit are worth 1"
    )
    scale[...] = gp.Sum(i, own_used[i] * input_weight[i]) == 1

    compare = gp.Equation(
        m, "compare", domain=u, description="no unit has a score of more than 1"
    )
    compare[u] = gp.Sum(o, made[u, o] * output_weight[o]) <= gp.Sum(
        i, used[u, i] * input_weight[i]
    )

    return gp.Model(
        m,
        "efficiency",
        equations=m.getEquations(),
        problem="LP",
        sense="max",
        objective=gp.Sum(o, own_made[o] * output_weight[o]),
    )


def evaluate(model: gp.Model, data: Data, unit: int) -> float:
    """Return the best possible score of a unit."""
    m = model.container
    for name, table in (("own_used", data.inputs), ("own_made", data.outputs)):
        amounts = table[table["unit"] == unit]
        m[name].setRecords(amounts[["measure", "amount"]])
    model.solve()
    if model.status != gp.ModelStatus.OptimalGlobal:
        raise RuntimeError(f"Unit {unit} was not solved: {model.status.name}")
    return model.objective_value


def main(name: str = "dea2-out") -> None:
    data = load(name)
    model = build_model(data)
    m = model.container
    units = data.inputs["unit"].unique()

    # The model is the same for all units, except for these two parameters. Freezing it
    # makes the solves much faster, because GAMSPy doesn't generate the model again.
    model.freeze(modifiables=[m["own_used"], m["own_made"]])
    scores = pd.Series([evaluate(model, data, unit) for unit in units], index=units)
    model.unfreeze()

    print(f"{name}: {(scores > 1 - 1e-6).sum()} of {len(units)} units are efficient")
    print("Scores of the others:")
    print(scores[scores <= 1 - 1e-6].sort_values().to_string(float_format="%.4f"))


if __name__ == "__main__":
    main(*sys.argv[1:])
