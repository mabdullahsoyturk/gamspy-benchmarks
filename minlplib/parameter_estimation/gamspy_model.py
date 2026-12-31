"""Parameter estimation: fit a curve to points when both x and y have errors."""

import sys

import gamspy as gp

from minlplib.parameter_estimation.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.points.index, description="points")

    # Parameters
    measured_x = gp.Parameter(m, "measured_x", domain=i, records=data.points["x"])
    measured_y = gp.Parameter(m, "measured_y", domain=i, records=data.points["y"])

    # Variables
    x = gp.Variable(m, "x", domain=i, description="corrected x")
    x.lo[i] = measured_x[i] - data.reach
    x.up[i] = measured_x[i] + data.reach
    x.l[i] = measured_x[i]
    y = gp.Variable(m, "y", domain=i, description="corrected y")
    y.lo[i] = measured_y[i] - data.reach
    y.up[i] = measured_y[i] + data.reach
    y.l[i] = measured_y[i]
    a = gp.Variable(m, "a", description="first parameter of the curve")
    b = gp.Variable(m, "b", description="second parameter of the curve")
    for parameter in (a, b):
        least, most = data.limits.loc[parameter.name]
        parameter.lo[...] = least
        parameter.up[...] = most
        parameter.l[...] = (least + most) / 2

    # Equations
    on_curve = gp.Equation(
        m, "on_curve", domain=i, description="the corrected points are on the curve"
    )
    if data.curve == "line":
        on_curve[i] = y[i] == a + b * x[i]
    else:
        on_curve[i] = y[i] == a + 1 / (x[i] - b)

    # Objective
    error = gp.Sum(
        i, gp.math.sqr(x[i] - measured_x[i]) + gp.math.sqr(y[i] - measured_y[i])
    )
    return gp.Model(
        m,
        "parameter_estimation",
        equations=[on_curve],
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=error,
    )


def main() -> None:
    data = load(sys.argv[1] if len(sys.argv) > 1 else "ex8_4_3")
    model = build_model(data)
    model.solve()

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    a, b = (model.container[name].toValue() for name in ("a", "b"))
    print(f"Sum of the squared errors: {model.objective_value:.6f}")
    if data.curve == "line":
        print(f"y = {a:.4f} + {b:.4f} x")
    else:
        print(f"y = {a:.4f} + 1 / (x - {b:.4f})")


if __name__ == "__main__":
    main()
