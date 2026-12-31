"""Container loading: load boxes into one or several containers."""

import math
import sys
from collections.abc import Iterable

import gamspy as gp

from or_library.container_loading.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    shapes = data.shapes

    # Sets
    c = gp.Set(
        m, "c", records=range(1, data.max_containers + 1), description="containers"
    )
    t = gp.Set(m, "t", records=data.boxes["type"], description="types of boxes")
    s = gp.Set(
        m, "s", records=shapes["shape"], description="shapes: boxes turned in some way"
    )
    x = gp.Set(m, "x", records=data.x_positions, description="positions along x")
    y = gp.Set(m, "y", records=data.y_positions, description="positions along y")
    z = gp.Set(m, "z", records=data.z_positions, description="positions along z")
    u = gp.Alias(m, "u", x)
    v = gp.Alias(m, "v", y)
    w = gp.Alias(m, "w", z)
    shape_of = gp.Set(
        m,
        "shape_of",
        domain=[s, t],
        records=shapes[["shape", "type"]],
        description="shape s is a way to turn a box of type t",
    )
    length, width, height = data.container
    covers_x = gp.Set(
        m,
        "covers_x",
        domain=[s, x, u],
        records=find_covered(shapes["length"], data.x_positions, length),
        description="shape s lies over position u if it starts at x",
    )
    covers_y = gp.Set(
        m,
        "covers_y",
        domain=[s, y, v],
        records=find_covered(shapes["width"], data.y_positions, width),
        description="shape s lies over position v if it starts at y",
    )
    covers_z = gp.Set(
        m,
        "covers_z",
        domain=[s, z, w],
        records=find_covered(shapes["height"], data.z_positions, height),
        description="shape s lies over position w if it starts at z",
    )
    # A shape that stays in the container lies at least over its own position.
    fits = gp.Set(
        m, "fits", domain=[s, x, y, z], description="shape s can start at (x, y, z)"
    )
    fits[s, x, y, z] = covers_x[s, x, x] & covers_y[s, y, y] & covers_z[s, z, z]

    # Parameters
    count = gp.Parameter(
        m,
        "count",
        domain=t,
        records=data.boxes,
        description="number of boxes of type t",
    )
    share = gp.Parameter(
        m,
        "share",
        domain=s,
        records=shapes[["shape"]].assign(
            share=shapes["length"]
            * shapes["width"]
            * shapes["height"]
            / math.prod(data.container)
        ),
        description="share of the volume of a container that shape s takes",
    )

    # Variables
    use = gp.Variable(
        m, "use", type="binary", domain=c, description="1 if container c is used"
    )
    place = gp.Variable(
        m,
        "place",
        type="binary",
        domain=[c, s, x, y, z],
        description="1 if a box with shape s starts at (x, y, z) in container c",
    )

    # Equations
    load_boxes = gp.Equation(
        m,
        "load_boxes",
        domain=t,
        description="all boxes are loaded, or as many as fit in one container",
    )
    loaded = gp.Sum(
        (c, shape_of[s, t], x, y, z), place[c, s, x, y, z].where[fits[s, x, y, z]]
    )
    load_boxes[t] = loaded == count[t] if data.load_all else loaded <= count[t]

    no_overlap = gp.Equation(
        m,
        "no_overlap",
        domain=[c, u, v, w],
        description="at most one box lies over (u, v, w), none in an unused container",
    )
    no_overlap[c, u, v, w] = (
        gp.Sum(
            fits[s, x, y, z].where[
                covers_x[s, x, u] & covers_y[s, y, v] & covers_z[s, z, w]
            ],
            place[c, s, x, y, z],
        )
        <= use[c]
    )

    # This constraint isn't needed for a correct solution, but it helps the solver.
    limit_volume = gp.Equation(
        m, "limit_volume", domain=c, description="the boxes in c aren't too large"
    )
    limit_volume[c] = (
        gp.Sum(fits[s, x, y, z], share[s] * place[c, s, x, y, z]) <= use[c]
    )
    equations = [load_boxes, no_overlap, limit_volume]

    if data.load_all:
        # This one isn't needed either. Without it, it wouldn't matter which containers
        # are used, so there would be many solutions with the same value.
        in_order = gp.Equation(
            m,
            "in_order",
            domain=c,
            description="container c is only used if the one before it is used too",
        )
        in_order[c].where[c.val > 1] = use[c] <= use[c - 1]
        equations.append(in_order)
        sense, objective = "min", gp.Sum(c, use[c])
    else:
        sense = "max"
        objective = gp.Sum((c, fits[s, x, y, z]), share[s] * place[c, s, x, y, z])

    return gp.Model(
        m,
        "container_loading",
        equations=equations,
        problem="MIP",
        sense=sense,
        objective=objective,
    )


def find_covered(
    sizes: Iterable[int], positions: list[int], limit: int
) -> list[tuple[int, int, int]]:
    """List the positions that each shape lies over, for each possible start."""
    return [
        (shape, start, position)
        for shape, size in enumerate(sizes, start=1)
        for start in positions
        if start + size <= limit
        for position in positions
        if start <= position < start + size
    ]


def get_places(model: gp.Model) -> list[tuple[int, int, int, int, int]]:
    """Return the container, the shape and the position of each box."""
    place = model.container["place"].records
    chosen = place.loc[place["level"] > 0.5, ["c", "s", "x", "y", "z"]].astype(int)
    return list(chosen.itertuples(index=False, name=None))


def main(name: str = "thpack9-10") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    if data.load_all:
        print(f"{name}: {model.objective_value:.0f} containers")
    else:
        print(f"{name}: {model.objective_value:.1%} of the volume is filled")
    shapes = data.shapes.set_index("shape")
    loaded = 0
    for container, shape, x, y, z in get_places(model):
        if container != loaded:
            print(f"Container {container}:")
            loaded = container
        length, width, height = shapes.loc[shape, ["length", "width", "height"]]
        print(f"  {length} x {width} x {height} at ({x}, {y}, {z})")


if __name__ == "__main__":
    main(*sys.argv[1:])
