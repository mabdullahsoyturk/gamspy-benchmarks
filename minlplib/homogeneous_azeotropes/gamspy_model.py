"""Homogeneous azeotropes: find the mixtures that boil without changing."""

from itertools import combinations
from math import log

import gamspy as gp

from minlplib.homogeneous_azeotropes.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.wilson.index, description="components")
    j = gp.Alias(m, "j", i)
    q = gp.Alias(m, "q", i)
    n = gp.Set(m, "n", records=data.antoine.columns, description="Antoine numbers")

    # Parameters
    antoine = gp.Parameter(
        m,
        "antoine",
        domain=[i, n],
        records=data.antoine,
        uels_on_axes=True,
        description="for the vapor pressure",
    )
    wilson = gp.Parameter(
        m,
        "wilson",
        domain=[i, j],
        records=data.wilson,
        uels_on_axes=True,
        description="interaction of two components in the liquid",
    )

    # Variables
    x = gp.Variable(m, "x", domain=i, description="mole fraction")
    x.lo[i] = data.least_share
    x.up[i] = 1
    temperature = gp.Variable(m, "temperature", description="degrees Celsius")
    temperature.lo[...] = data.lowest
    temperature.up[...] = data.highest
    error = gp.Variable(m, "error", type="positive", description="largest difference")

    # Equations
    fractions = gp.Equation(m, "fractions", description="the fractions add up to 1")
    fractions[...] = gp.Sum(i, x[i]) == 1

    # A component that prefers its own kind leaves the liquid more easily. The Wilson
    # equation gives the logarithm of this effect. In an azeotrope, each component
    # pushes out of the liquid with the pressure around it.
    activity = (
        1
        - gp.math.log(gp.Sum(j, wilson[i, j] * x[j]))
        - gp.Sum(j, wilson[j, i] * x[j] / gp.Sum(q, wilson[j, q] * x[q]))
    )
    vapor_pressure = log(10) * (
        antoine[i, "a"] - antoine[i, "b"] / (temperature + antoine[i, "c"])
    )
    difference = activity + vapor_pressure - log(data.pressure)
    not_above = gp.Equation(
        m, "not_above", domain=i, description="error is large enough"
    )
    not_above[i] = difference <= error
    not_below = gp.Equation(
        m, "not_below", domain=i, description="error is large enough"
    )
    not_below[i] = difference >= -error

    return gp.Model(
        m,
        "homogeneous_azeotropes",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=error,
    )


def find_azeotropes(data: Data) -> list[dict[str, float]]:
    """Return the fractions and the temperature of each azeotrope.

    Each group of components has its own azeotropes. For each group, start once near
    each pure component and once with equal fractions.
    """
    azeotropes = []
    components = list(data.wilson.index)
    for size in range(2, len(components) + 1):
        for group in combinations(components, size):
            model = build_model(data.select(list(group)))
            m = model.container
            x, temperature = m["x"], m["temperature"]
            for main_share, main in [(1 / size, group[0]), *((0.8, c) for c in group)]:
                x.l[x.domain[0]] = (1 - main_share) / (size - 1)
                x.l[main] = main_share
                temperature.l[...] = (data.lowest + data.highest) / 2
                model.solve()
                if model.status != gp.ModelStatus.OptimalLocal:
                    continue
                point = x.toDict() | {"temperature": temperature.toValue()}
                if (
                    model.objective_value < 1e-7
                    and min(point.values()) > 1e-4
                    and not any(is_same(point, other) for other in azeotropes)
                ):
                    azeotropes.append(point)
    return azeotropes


def is_same(point: dict[str, float], other: dict[str, float]) -> bool:
    return point.keys() == other.keys() and all(
        abs(point[key] - other[key]) < 1e-3 for key in point
    )


def main() -> None:
    for point in find_azeotropes(load()):
        temperature = point.pop("temperature")
        mixture = ", ".join(f"{share:.1%} {name}" for name, share in point.items())
        print(f"{temperature:.2f} degrees Celsius: {mixture}")


if __name__ == "__main__":
    main()
