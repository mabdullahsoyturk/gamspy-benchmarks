"""Container loading with weights: fill a container, without crushing any box."""

import math
import sys

import gamspy as gp

from or_library.container_loading_with_weights.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    shapes, places = data.shapes, data.places

    # Sets
    t = gp.Set(m, "t", records=data.boxes["type"], description="types of boxes")
    s = gp.Set(
        m, "s", records=shapes["shape"], description="shapes: boxes turned in some way"
    )
    x = gp.Set(m, "x", records=sorted(set(places["x"])), description="starts along x")
    y = gp.Set(m, "y", records=sorted(set(places["y"])), description="starts along y")
    z = gp.Set(m, "z", records=data.z_points, description="starts along z")
    u = gp.Set(m, "u", domain=x, records=data.x_points, description="points along x")
    v = gp.Set(m, "v", domain=y, records=data.y_points, description="points along y")
    w = gp.Alias(m, "w", z)
    shape_of = gp.Set(
        m,
        "shape_of",
        domain=[s, t],
        records=shapes[["shape", "type"]],
        description="shape s is a way to turn a box of type t",
    )
    fits = gp.Set(
        m,
        "fits",
        domain=[s, x, y, z],
        records=places,
        description="shape s can start at (x, y, z)",
    )

    # Parameters
    count = gp.Parameter(
        m,
        "count",
        domain=t,
        records=data.boxes,
        description="number of boxes of type t",
    )

    def read(column: str, description: str) -> gp.Parameter:
        records = shapes[["shape", column]]
        return gp.Parameter(
            m, column, domain=s, records=records, description=description
        )

    length = read("length", "length of shape s in cm")
    width = read("width", "width of shape s in cm")
    height = read("height", "height of shape s in cm")
    pressure = read("pressure", "weight on each square cm below shape s, in grams")
    strength = read("strength", "largest load on each square cm of shape s, in grams")
    share = gp.Parameter(
        m, "share", domain=s, description="share of the container that shape s takes"
    )
    share[s] = length[s] * width[s] * height[s] / math.prod(data.container)

    # Which points does each shape lie over, if it starts at x, y or z?
    covers_x = gp.Set(m, "covers_x", domain=[s, x, x], description="s at x covers u")
    covers_x[s, x, u] = (x.val <= u.val) & (u.val < x.val + length[s])
    covers_y = gp.Set(m, "covers_y", domain=[s, y, y], description="s at y covers v")
    covers_y[s, y, v] = (y.val <= v.val) & (v.val < y.val + width[s])
    covers_z = gp.Set(m, "covers_z", domain=[s, z, z], description="s at z covers w")
    covers_z[s, z, w] = (z.val <= w.val) & (w.val < z.val + height[s])
    # A weak shape can't even carry the lightest box, so it blocks everything above it.
    blocks_z = gp.Set(
        m, "blocks_z", domain=[s, z, z], description="s at z covers w, or blocks it"
    )
    weak = strength[s] < shapes["pressure"].min()
    blocks_z[s, z, w] = covers_z[s, z, w] | (weak & (z.val <= w.val))

    # Variables
    place = gp.Variable(
        m,
        "place",
        type="binary",
        domain=[s, x, y, z],
        description="1 if a box with shape s starts at (x, y, z)",
    )

    # Equations
    limit_boxes = gp.Equation(
        m, "limit_boxes", domain=t, description="there are only so many boxes of type t"
    )
    limit_boxes[t] = (
        gp.Sum((shape_of[s, t], x, y, z), place[s, x, y, z].where[fits[s, x, y, z]])
        <= count[t]
    )
    no_overlap = gp.Equation(
        m,
        "no_overlap",
        domain=[x, y, z],
        description="at most one box lies over or blocks the point (u, v, w)",
    )
    over_point = covers_x[s, x, u] & covers_y[s, y, v]
    no_overlap[u, v, w] = (
        gp.Sum(
            fits[s, x, y, z].where[over_point & blocks_z[s, z, w]],
            place[s, x, y, z],
        )
        <= 1
    )
    # No box together with its load is heavier than this. So the constraint only limits
    # the load above a point if a box lies over that point.
    any_load = (shapes["pressure"] + shapes["strength"]).max()
    limit_load = gp.Equation(
        m,
        "limit_load",
        domain=[x, y, z],
        description="a box over (u, v, w) can carry all boxes above that point",
    )
    limit_load[u, v, w] = gp.Sum(
        fits[s, x, y, z].where[over_point & (z.val > w.val)],
        pressure[s] * place[s, x, y, z],
    ) <= any_load - gp.Sum(
        fits[s, x, y, z].where[over_point & covers_z[s, z, w]],
        (any_load - strength[s]) * place[s, x, y, z],
    )

    return gp.Model(
        m,
        "container_loading_with_weights",
        equations=[limit_boxes, no_overlap, limit_load],
        problem="MIP",
        sense="max",
        objective=gp.Sum(fits[s, x, y, z], share[s] * place[s, x, y, z]),
    )


def get_places(model: gp.Model) -> list[tuple[int, int, int, int]]:
    """Return the shape and the position of each box, from the bottom to the top."""
    place = model.container["place"].records
    chosen = place.loc[place["level"] > 0.5, ["s", "x", "y", "z"]].astype(int)
    return list(chosen.sort_values(["z", "x", "y"]).itertuples(index=False, name=None))


def main(name: str = "example-1") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: {model.objective_value:.2%} of the volume is filled")
    shapes = data.shapes.set_index("shape")
    for shape, x, y, z in get_places(model):
        length, width, height = shapes.loc[shape, ["length", "width", "height"]]
        print(f"  {length:.0f} x {width:.0f} x {height:.0f} at ({x}, {y}, {z})")


if __name__ == "__main__":
    main(*sys.argv[1:])
