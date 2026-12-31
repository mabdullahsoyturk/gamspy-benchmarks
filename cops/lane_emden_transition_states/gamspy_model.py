"""Lane-Emden transition state: find the lowest path across a ridge of energy."""

import sys

import gamspy as gp

from cops.lane_emden_transition_states.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets. The points of the path come first, because their order matters. GAMS keeps
    # the order in which it first sees a label, and the nodes are numbered too.
    k = gp.Set(m, "k", records=range(data.points + 2), description="points of the path")
    nodes = data.energy.weight.index
    i = gp.Set(m, "i", records=nodes, description="nodes inside the area")
    j = gp.Alias(m, "j", alias_with=i)
    linked = gp.Set(
        m,
        "linked",
        domain=[i, j],
        records=data.stiffness.iloc[:, :2],
        description="nodes that are the same or neighbors in the mesh",
    )

    # Parameters
    stiffness = gp.Parameter(
        m,
        "stiffness",
        domain=[i, j],
        records=data.stiffness,
        description="energy from the values at i and j",
    )
    weight = gp.Parameter(
        m,
        "weight",
        domain=i,
        records=data.energy.weight,
        description="energy that the value at i takes away",
    )

    # Variables
    value = gp.Variable(
        m,
        "value",
        domain=[k, i],
        records=data.start,
        description="value at node i of the function at point k of the path",
    )
    value.fx[k, i].where[k.first | k.last] = value.l[k, i]
    height = gp.Variable(m, "height", description="highest energy on the path")

    # Equations
    energy = (
        gp.Sum(linked[i, j], stiffness[i, j] * value[k, i] * value[k, j]) / 2
        - gp.Sum(i, weight[i] * gp.math.power(value[k, i], 4)) / 4
    )
    stay_below = gp.Equation(
        m,
        "stay_below",
        domain=k,
        description="no point has more energy than the height",
    )
    stay_below[k].where[~k.first & ~k.last] = energy <= height

    step = gp.Equation(
        m, "step", domain=k, description="the next point is not too far away"
    )
    step[k].where[~k.last] = (
        gp.Sum(i, gp.math.sqr(value[k + 1, i] - value[k, i])) <= data.max_step**2
    )

    return gp.Model(
        m,
        "transition_states",
        equations=[stay_below, step],
        problem="NLP",
        sense="min",
        objective=height,
    )


def run(data: Data) -> None:
    model = build_model(data)
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {data.points} points: {model.status.name}")

    print(f"{data.points} points: highest energy {model.objective_value:.6g}")
    path = model.container["value"].toDense()
    print("Energy along the path:", *(f"{data.energy.value(u):.4g}" for u in path))


def main(points: str = "20") -> None:
    run(load(points))


if __name__ == "__main__":
    main(*sys.argv[1:])
