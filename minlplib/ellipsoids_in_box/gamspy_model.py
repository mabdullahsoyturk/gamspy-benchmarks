"""Pack ellipsoids into a box that is as small as possible."""

import sys

import gamspy as gp
import numpy as np

from minlplib.ellipsoids_in_box.data_loader import Data, load

STARTS = 100


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    sqr = gp.math.sqr

    # Sets
    i = gp.Set(
        m,
        "i",
        records=[f"ellipsoid-{n}" for n in range(1, len(data.ellipsoids) + 1)],
        description="ellipsoids",
    )
    j = gp.Alias(m, "j", i)
    k = gp.Set(m, "k", records=["long", "middle", "short"], description="own axes")
    other = gp.Alias(m, "other", k)
    d = gp.Set(m, "d", records=["x", "y", "z"], description="directions of the box")
    pair = gp.Set(m, "pair", domain=[i, j], description="each pair once")
    pair[i, j] = gp.Ord(i) < gp.Ord(j)

    # Parameters
    radius = gp.Parameter(
        m,
        "radius",
        domain=[i, k],
        records=np.array(data.ellipsoids, dtype=float),
        description="half the length of an axis",
    )
    largest = gp.Parameter(
        m,
        "largest",
        domain=d,
        records=list(zip("xyz", data.box, strict=True)),
        description="side of the box",
    )

    # Variables
    side = gp.Variable(m, "side", type="positive", domain=d, description="of the box")
    center = gp.Variable(m, "center", domain=[i, d], description="of an ellipsoid")
    axis = gp.Variable(
        m, "axis", domain=[i, k, d], description="direction of an axis, with length 1"
    )
    reach = gp.Variable(
        m, "reach", domain=[i, d], description="from the center to the end"
    )
    across = gp.Variable(
        m, "across", domain=[i, j, d], description="direction across the plane"
    )
    first_reach = gp.Variable(
        m, "first_reach", domain=[i, j], description="of ellipsoid i to the plane"
    )
    second_reach = gp.Variable(
        m, "second_reach", domain=[i, j], description="of ellipsoid j to the plane"
    )
    side.up[d] = largest[d]
    for unit in (axis, across):
        unit.lo[unit.domain] = -1
        unit.up[unit.domain] = 1
    # An ellipsoid always reaches at least half as far as its shortest axis is long.
    reach.lo[i, d] = radius[i, "short"]
    first_reach.lo[pair[i, j]] = radius[i, "short"]
    second_reach.lo[pair[i, j]] = radius[j, "short"]

    # Equations
    same = gp.Number(1).where[gp.Ord(k) == gp.Ord(other)]
    right_angles = gp.Equation(
        m, "right_angles", domain=[i, k, k], description="axes of an ellipsoid"
    )
    right_angles[i, k, other].where[gp.Ord(k) <= gp.Ord(other)] = (
        gp.Sum(d, axis[i, k, d] * axis[i, other, d]) == same
    )
    box_reach = gp.Equation(
        m, "box_reach", domain=[i, d], description="reach to the sides of the box"
    )
    box_reach[i, d] = sqr(reach[i, d]) == gp.Sum(k, sqr(radius[i, k] * axis[i, k, d]))
    after_start = gp.Equation(
        m, "after_start", domain=[i, d], description="ellipsoid is in the box"
    )
    after_start[i, d] = center[i, d] >= reach[i, d]
    before_end = gp.Equation(
        m, "before_end", domain=[i, d], description="ellipsoid is in the box"
    )
    before_end[i, d] = center[i, d] + reach[i, d] <= side[d]
    length_one = gp.Equation(
        m, "length_one", domain=[i, j], description="length of the direction"
    )
    length_one[pair[i, j]] = gp.Sum(d, sqr(across[i, j, d])) == 1
    plane_reach_i = gp.Equation(
        m, "plane_reach_i", domain=[i, j], description="reach of i to the plane"
    )
    plane_reach_i[pair[i, j]] = sqr(first_reach[i, j]) == gp.Sum(
        k, sqr(radius[i, k] * gp.Sum(d, axis[i, k, d] * across[i, j, d]))
    )
    plane_reach_j = gp.Equation(
        m, "plane_reach_j", domain=[i, j], description="reach of j to the plane"
    )
    plane_reach_j[pair[i, j]] = sqr(second_reach[i, j]) == gp.Sum(
        k, sqr(radius[j, k] * gp.Sum(d, axis[j, k, d] * across[i, j, d]))
    )
    apart = gp.Equation(m, "apart", domain=[i, j], description="a plane fits between")
    apart[pair[i, j]] = (
        gp.Sum(d, across[i, j, d] * (center[j, d] - center[i, d]))
        >= first_reach[i, j] + second_reach[i, j]
    )

    # Objective
    return gp.Model(
        m,
        "ellipsoids_in_box",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=side["x"] * side["y"] * side["z"],
    )


def solve(data: Data, target: float = 0) -> gp.Model:
    """Return the best solution from random starts. Stop early at the target."""
    model = build_model(data)
    m = model.container
    names = ("side", "center", "axis", "reach", "across", "first_reach", "second_reach")
    side, center, axis, reach, across, first_reach, second_reach = (
        m[name] for name in names
    )
    i, j, k, d, pair, radius = (m[n] for n in ("i", "j", "k", "d", "pair", "radius"))
    place = gp.Parameter(m, "place", domain=[i, d], description="random center")
    turned = gp.Parameter(m, "turned", domain=[i, k, d], description="random axes")
    space = gp.Parameter(m, "space", domain=d, description="for the random centers")
    # The centers don't have to be farther apart than all ellipsoids in a row.
    row = 2 * sum(max(radii) for radii in data.ellipsoids)
    space.setRecords(np.minimum(data.box, row))
    distance = gp.Parameter(m, "distance", domain=[i, j], description="of the centers")

    def set_start(rng: np.random.Generator) -> None:
        count = len(data.ellipsoids)
        place.setRecords(rng.random((count, 3)))
        # The Q matrix of a random matrix has random columns with right angles.
        turned.setRecords(np.linalg.qr(rng.normal(size=(count, 3, 3)))[0])
        side.l[d] = space[d]
        center.l[i, d] = space[d] * place[i, d]
        axis.l[i, k, d] = turned[i, k, d]
        reach.l[i, d] = gp.math.sqrt(
            gp.Sum(k, gp.math.sqr(radius[i, k] * axis.l[i, k, d]))
        )
        distance[pair[i, j]] = gp.math.sqrt(
            gp.Sum(d, gp.math.sqr(center.l[j, d] - center.l[i, d]))
        )
        across.l[pair[i, j], d] = (center.l[j, d] - center.l[i, d]) / distance[i, j]
        first_reach.l[pair[i, j]] = radius[i, "long"]
        second_reach.l[pair[i, j]] = radius[j, "long"]

    rng = np.random.default_rng(1)
    best, best_levels = float("inf"), None
    for _ in range(STARTS):
        set_start(rng)
        volume = solve_once(model)
        if volume < best:
            best = volume
            best_levels = {name: m[name].records.copy() for name in names}
        if best <= target:
            return model
    if best_levels is None:
        sys.exit("No solution found")
    # Go back to the best solution.
    for name, records in best_levels.items():
        m[name].setRecords(records)
    if solve_once(model) > best + 1e-6:
        raise RuntimeError("The solver didn't stay at the best solution")
    return model


def solve_once(model: gp.Model) -> float:
    """Return the volume, or infinity if the solver finds no solution."""
    model.solve(solver="CONOPT")
    solved = model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    return model.objective_value if solved else float("inf")


def main() -> None:
    data = load(*sys.argv[1:2])
    model = solve(data)

    m = model.container
    side = m["side"].toDict()
    print(f"Volume: {model.objective_value:.6f}")
    print(f"Box: {side['x']:.4f} by {side['y']:.4f} by {side['z']:.4f}")
    center, axis = m["center"].toDense(), m["axis"].toDense()
    for name, (x, y, z), axes in zip(m["i"].toList(), center, axis, strict=True):
        long = ", ".join(f"{part:.3f}" for part in axes[0])
        print(f"{name}: center ({x:.4f}, {y:.4f}, {z:.4f}), longest axis ({long})")


if __name__ == "__main__":
    main()
