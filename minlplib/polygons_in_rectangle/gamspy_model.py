"""Cut circles and polygons from a rectangle that is as small as possible."""

import sys
from math import degrees, pi

import gamspy as gp
import numpy as np

from minlplib.polygons_in_rectangle.data_loader import Data, load, move_to_middle

STARTS = 500


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    sqr = gp.math.sqr
    # A circle is a single point with a radius around it, and a polygon is the hull of
    # its corners.
    circles = [f"circle-{n}" for n in range(1, len(data.radii) + 1)]
    polygons = [f"polygon-{n}" for n in range(1, len(data.polygons) + 1)]
    points = {name: [(0, 0)] for name in circles} | dict(
        zip(polygons, map(move_to_middle, data.polygons), strict=True)
    )
    corners = [
        (name, f"point-{number}", x, y)
        for name, own in points.items()
        for number, (x, y) in enumerate(own, start=1)
    ]

    # Sets
    i = gp.Set(m, "i", records=[*circles, *polygons], description="objects")
    j = gp.Alias(m, "j", i)
    turns = gp.Set(
        m, "turns", domain=i, records=polygons, description="objects to rotate"
    )
    k = gp.Set(
        m, "k", records=sorted({row[1] for row in corners}), description="points"
    )
    of = gp.Set(
        m,
        "of",
        domain=[i, k],
        records=[row[:2] for row in corners],
        description="points of an object",
    )
    d = gp.Set(m, "d", records=["width", "length"], description="directions")
    pair = gp.Set(m, "pair", domain=[i, j], description="each pair of objects once")
    pair[i, j] = gp.Ord(i) < gp.Ord(j)

    # Parameters
    radius = gp.Parameter(
        m,
        "radius",
        domain=i,
        records=list(zip(circles, data.radii, strict=True)),
        description="of a circle, and 0 for a polygon",
    )
    own_x = gp.Parameter(
        m,
        "own_x",
        domain=[i, k],
        records=[(name, point, x) for name, point, x, _ in corners],
        description="point before the object is moved",
    )
    own_y = gp.Parameter(
        m,
        "own_y",
        domain=[i, k],
        records=[(name, point, y) for name, point, _, y in corners],
        description="point before the object is moved",
    )
    plate = gp.Parameter(
        m,
        "plate",
        domain=d,
        records=list(zip(["width", "length"], data.plate, strict=True)),
        description="largest side",
    )

    # Variables
    side = gp.Variable(m, "side", type="positive", domain=d, description="of rectangle")
    place = gp.Variable(m, "place", domain=[i, d], description="middle of the object")
    cosine = gp.Variable(m, "cosine", domain=i, description="of the rotation")
    sine = gp.Variable(m, "sine", domain=i, description="of the rotation")
    at = gp.Variable(m, "at", domain=[i, k, d], description="where a point is")
    across = gp.Variable(
        m, "across", domain=[i, j, d], description="direction across the line"
    )
    offset = gp.Variable(m, "offset", domain=[i, j], description="of the line")
    side.up[d] = plate[d]
    for unit in (cosine, sine, across):
        unit.lo[unit.domain] = -1
        unit.up[unit.domain] = 1
    # A circle doesn't have to be rotated.
    cosine.fx[i].where[~turns[i]] = 1
    sine.fx[i].where[~turns[i]] = 0

    # Equations
    rotation = gp.Equation(m, "rotation", domain=i, description="sine fits to cosine")
    rotation[turns[i]] = sqr(cosine[i]) + sqr(sine[i]) == 1
    point_x = gp.Equation(m, "point_x", domain=[i, k], description="rotate and move")
    point_x[of[i, k]] = (
        at[i, k, "width"]
        == place[i, "width"] + own_x[i, k] * cosine[i] - own_y[i, k] * sine[i]
    )
    point_y = gp.Equation(m, "point_y", domain=[i, k], description="rotate and move")
    point_y[of[i, k]] = (
        at[i, k, "length"]
        == place[i, "length"] + own_x[i, k] * sine[i] + own_y[i, k] * cosine[i]
    )
    after_start = gp.Equation(
        m, "after_start", domain=[i, k, d], description="objects are in the rectangle"
    )
    after_start[of[i, k], d] = at[i, k, d] >= radius[i]
    before_end = gp.Equation(
        m, "before_end", domain=[i, k, d], description="objects are in the rectangle"
    )
    before_end[of[i, k], d] = at[i, k, d] + radius[i] <= side[d]
    length_one = gp.Equation(
        m, "length_one", domain=[i, j], description="length of the direction"
    )
    length_one[pair[i, j]] = gp.Sum(d, sqr(across[i, j, d])) == 1
    first_side = gp.Equation(
        m, "first_side", domain=[i, j, k], description="object is on this side"
    )
    first_side[i, j, k].where[pair[i, j] & of[i, k]] = (
        gp.Sum(d, across[i, j, d] * at[i, k, d]) + radius[i] <= offset[i, j]
    )
    second_side = gp.Equation(
        m, "second_side", domain=[i, j, k], description="object is on the other side"
    )
    second_side[i, j, k].where[pair[i, j] & of[j, k]] = (
        gp.Sum(d, across[i, j, d] * at[j, k, d]) - radius[j] >= offset[i, j]
    )

    # Objective
    return gp.Model(
        m,
        "polygons_in_rectangle",
        equations=m.getEquations(),
        problem=gp.Problem.QCP,
        sense=gp.Sense.MIN,
        objective=side["width"] * side["length"] - data.area,
    )


def solve(data: Data, target: float = 0) -> gp.Model:
    """Return the best solution from many starts. Stop early at the target."""
    model = build_model(data)
    m = model.container
    free = [
        m[name]
        for name in ("side", "place", "cosine", "sine", "at", "across", "offset")
    ]
    place, side, plate = m["place"], m["side"], m["plate"]
    i, j, k, d, turns, of, pair = (
        m[name] for name in ("i", "j", "k", "d", "turns", "of", "pair")
    )
    start = gp.Parameter(m, "start", domain=[i, d], description="random place")
    angle = gp.Parameter(m, "angle", domain=i, description="random rotation")
    distance = gp.Parameter(m, "distance", domain=[i, j], description="of the places")
    cosine, sine, at, across = m["cosine"], m["sine"], m["at"], m["across"]

    def set_start(rng: np.random.Generator) -> None:
        count = len(data.radii) + len(data.polygons)
        places = rng.uniform(0, data.plate, (count, 2))
        angles = rng.uniform(-pi, pi, count)
        if best_start is not None and rng.random() < 0.7:
            # Only move one or two objects of the best solution.
            stays = rng.permutation(count) >= rng.integers(1, 3)
            places[stays], angles[stays] = (old[stays] for old in best_start)
        start.setRecords(places)
        angle.setRecords(angles)
        side.l[d] = plate[d]
        place.l[i, d] = start[i, d]
        cosine.l[turns[i]] = gp.math.cos(angle[i])
        sine.l[turns[i]] = gp.math.sin(angle[i])
        at.l[of[i, k], d] = start[i, d]
        # The line between two objects is in the middle of their places.
        distance[pair[i, j]] = gp.math.sqrt(
            gp.Sum(d, gp.math.sqr(start[j, d] - start[i, d]))
        )
        across.l[pair[i, j], d] = (start[j, d] - start[i, d]) / distance[i, j]
        m["offset"].l[pair[i, j]] = gp.Sum(
            d, across.l[i, j, d] * (start[i, d] + start[j, d]) / 2
        )

    rng = np.random.default_rng(2)
    best, best_levels, best_start = float("inf"), None, None
    for _ in range(STARTS):
        set_start(rng)
        waste = solve_once(model)
        if waste < best:
            best = waste
            angles = np.arctan2(sine.toDense(), cosine.toDense())
            best_start = (place.toDense(), angles)
            best_levels = [variable.records.copy() for variable in free]
        if best <= target:
            return model
    if best_levels is None:
        sys.exit("No solution found")
    # Go back to the best solution.
    for variable, records in zip(free, best_levels, strict=True):
        variable.setRecords(records)
    if solve_once(model) > best + 1e-6:
        raise RuntimeError("The solver didn't stay at the best solution")
    return model


def solve_once(model: gp.Model) -> float:
    """Return the waste, or infinity if the solver finds no solution."""
    model.solve(solver="CONOPT")
    solved = model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    return model.objective_value if solved else float("inf")


def main() -> None:
    data = load(*sys.argv[1:2])
    model = solve(data)

    m = model.container
    side = m["side"].toDict()
    print(f"Waste: {model.objective_value:.6f}")
    print(f"Rectangle: {side['width']:.4f} by {side['length']:.4f}")
    place, sine, cosine = (m[name].toDict() for name in ("place", "sine", "cosine"))
    for name in m["i"].toList():
        x, y = place[name, "width"], place[name, "length"]
        angle = degrees(np.arctan2(sine[name], cosine[name]))
        print(f"{name}: at ({x:.4f}, {y:.4f}), rotated by {angle:.1f}°")


if __name__ == "__main__":
    main()
