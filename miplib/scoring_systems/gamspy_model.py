"""Choose whole-number points for features, so that their sum separates two classes."""

import sys

import gamspy as gp
import numpy as np

from miplib.scoring_systems.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    # Equal examples are only in the model once, with a weight.
    table = data.features.copy().assign(label=data.label)
    table = table.value_counts().rename("weight").reset_index()
    table.index = [f"e{number}" for number in range(1, len(table) + 1)]
    signed = table[data.features.columns].mul(table["label"], axis=0)

    # Sets
    e = gp.Set(m, "e", records=table.index, description="different examples")
    f = gp.Set(m, "f", records=data.features.columns, description="features")

    # Parameters
    x = gp.Parameter(
        m, "x", domain=[e, f], records=signed.to_numpy(), description="signed feature"
    )
    label = gp.Parameter(m, "label", domain=e, records=table["label"])
    weight = gp.Parameter(m, "weight", domain=e, records=table["weight"])
    # Only the features with the largest numbers can be used together.
    largest = np.sort(signed.abs().to_numpy(), axis=1)[:, -data.max_features :]
    most = gp.Parameter(
        m,
        "most",
        domain=e,
        records=data.max_points * largest.sum(axis=1) + data.max_start,
        description="largest possible score",
    )

    # Variables
    points = gp.Variable(m, "points", type="integer", domain=f, description="points")
    points.lo[f] = -data.max_points
    points.up[f] = data.max_points
    start = gp.Variable(m, "start", type="integer", description="start value")
    start.lo[...] = -data.max_start
    start.up[...] = data.max_start
    size = gp.Variable(
        m, "size", type="positive", domain=f, description="points without the sign"
    )
    size.up[f] = data.max_points
    use = gp.Variable(
        m, "use", type="binary", domain=f, description="1 if the feature has points"
    )
    error = gp.Variable(
        m, "error", type="binary", domain=e, description="1 if the class is wrong"
    )

    # Equations
    right = gp.Equation(m, "right", domain=e, description="the score has the sign")
    right[e] = (
        gp.Sum(f, x[e, f] * points[f]) + label[e] * start
        >= 1 - (most[e] + 1) * error[e]
    )
    positive_size = gp.Equation(
        m, "positive_size", domain=f, description="size, if > 0"
    )
    positive_size[f] = size[f] >= points[f]
    negative_size = gp.Equation(
        m, "negative_size", domain=f, description="size, if < 0"
    )
    negative_size[f] = size[f] >= -points[f]
    used = gp.Equation(
        m, "used", domain=f, description="only used features have points"
    )
    used[f] = size[f] <= data.max_points * use[f]
    few = gp.Equation(m, "few", description="largest number of features")
    few[...] = gp.Sum(f, use[f]) <= data.max_features

    return gp.Model(
        m,
        "scoring_systems",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(e, weight[e] * error[e])
        + data.price * gp.Sum(f, use[f])
        + data.point_price * gp.Sum(f, size[f]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    options = gp.Options(relative_optimality_gap=1e-6, time_limit=time_limit)
    model.solve(solver="CPLEX", options=options)


def main(name: str = "breastcancer-regularized") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    m = model.container
    print(f"Objective value: {model.objective_value:.4f}")
    print(f"Lower bound: {model.objective_estimation:.4f}")
    points = m["points"].toDense().round().astype(int)
    start = round(m["start"].toValue())
    print(f"Start value: {start}")
    for feature, value in zip(data.features.columns, points, strict=True):
        if value:
            print(f"{feature}: {value:+d} points")
    score = data.features.to_numpy() @ points + start
    wrong = np.sign(score) != data.label
    print(f"Errors: {wrong.sum()} of {len(wrong)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
