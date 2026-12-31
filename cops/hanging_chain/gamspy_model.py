"""Hanging chain: find the shape of a chain that hangs between two points."""

import sys

import gamspy as gp

from cops.hanging_chain.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    width = 1 / data.intervals

    # Sets
    i = gp.Set(
        m,
        "i",
        records=range(data.intervals + 1),
        description="points along the horizontal axis",
    )

    # Variables
    height = gp.Variable(
        m, "height", domain=i, description="height of the chain at point i"
    )
    slope = gp.Variable(
        m, "slope", domain=i, description="slope of the chain at point i"
    )
    height.fx[i].where[i.first] = data.left
    height.fx[i].where[i.last] = data.right

    # The solver starts from a parabola that sags between the two ends.
    position = (gp.Ord(i) - 1) * width
    rise = abs(data.right - data.left)
    lowest = 0.25 if data.right > data.left else 0.75
    height.l[i] = data.left + 2 * rise * position * (position - 2 * lowest)
    slope.l[i] = 4 * rise * (position - lowest)

    def stretch(point):
        """Length of the chain per unit of horizontal distance."""
        return gp.math.sqrt(1 + gp.math.sqr(slope[point]))

    # Equations
    # Every integral is approximated by the trapezoidal rule: the average of the values
    # at the two ends of an interval, times its width.
    next_height = gp.Equation(
        m, "next_height", domain=i, description="the slope determines the next height"
    )
    next_height[i].where[~i.last] = height[i + 1] == height[i] + width * (
        (slope[i] + slope[i + 1]) / 2
    )

    chain_length = gp.Equation(
        m, "chain_length", description="the chain has the given length"
    )
    chain_length[...] = (
        gp.Sum(i.where[~i.last], width * (stretch(i) + stretch(i + 1)) / 2)
        == data.length
    )

    energy = gp.Sum(
        i.where[~i.last],
        width * (height[i] * stretch(i) + height[i + 1] * stretch(i + 1)) / 2,
    )
    return gp.Model(
        m,
        "hanging_chain",
        equations=[next_height, chain_length],
        problem="NLP",
        sense="min",
        objective=energy,
    )


def main(intervals: str = "400") -> None:
    model = build_model(load(intervals))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {intervals} intervals: {model.status.name}")

    height = model.container["height"].records["level"]
    print(f"{intervals} intervals: potential energy {model.objective_value:.6g}")
    print(f"The lowest point is at height {height.min():.4f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
