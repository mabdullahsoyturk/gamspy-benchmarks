"""Pack rings into the fewest rectangles, where small rings can lie in larger ones."""

import math
import sys
from collections import Counter
from dataclasses import dataclass

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.recursive_circle_packing.data_loader import Data, load

STARTS = 40
# Rings that touch each other can have a scale slightly below 1.
TOLERANCE = 1e-6


@dataclass(frozen=True)
class Packing:
    """What is directly in each container, which is a rectangle or a ring."""

    containers: pd.DataFrame  # columns kind and room
    contents: dict[str, list[str]]  # the types of the rings in each container
    places: dict[str, np.ndarray]  # the centers of these rings, from its center


def get_containers(data: Data, rectangles: int) -> pd.DataFrame:
    """Return the rectangles and the rings that have room for a smaller ring."""
    rows = {
        f"rectangle-{number}": ("rectangle", data.width * data.height)
        for number in range(1, rectangles + 1)
    }
    smallest = data.types["outer"].min()
    for kind, ring in data.types.iterrows():
        if ring["inner"] >= smallest:
            for number in range(1, int(ring["count"]) + 1):
                rows[f"{kind}-{number}"] = (kind, math.pi * ring["inner"] ** 2)
    return pd.DataFrame.from_dict(rows, orient="index", columns=["kind", "room"])


def build_choice(
    data: Data, containers: pd.DataFrame, limit: dict[str, float]
) -> gp.Model:
    """Build the model that chooses the container of each ring."""
    m = gp.Container()
    types = data.types
    inner = containers["kind"].map(types["inner"])

    # Sets
    t = gp.Set(m, "t", records=types.index, description="types of rings")
    h = gp.Set(m, "h", records=containers.index, description="containers")
    fits = gp.Set(
        m,
        "fits",
        domain=[t, h],
        records=[
            (kind, container)
            for kind, outer in types["outer"].items()
            for container in containers.index[~(outer > inner)]
        ],
        description="this container is large enough for a ring of this type",
    )

    # Parameters
    count = gp.Parameter(
        m,
        "count",
        domain=t,
        records=types["count"].reset_index(),
        description="number of rings",
    )
    area = gp.Parameter(
        m,
        "area",
        domain=t,
        records=(math.pi * types["outer"] ** 2).reset_index(),
        description="area of the outer circle",
    )
    room = gp.Parameter(
        m,
        "room",
        domain=h,
        records=containers["room"].reset_index(),
        description="area in the container",
    )
    largest_share = gp.Parameter(
        m,
        "largest_share",
        domain=h,
        records=containers["kind"].map(limit).reset_index(),
        description="share of the room that the rings can fill",
    )

    # Variables
    inside = gp.Variable(
        m,
        "inside",
        type="integer",
        domain=[t, h],
        description="number of rings of a type directly in a container",
    )
    single = gp.Variable(
        m, "single", type="binary", domain=h, description="at most one ring is in here"
    )
    share = gp.Variable(
        m, "share", type="positive", description="largest share that is filled"
    )
    inside.up[fits[t, h]] = count[t]

    # Equations
    all_rings = gp.Equation(m, "all_rings", domain=t, description="pack each ring")
    all_rings[t] = gp.Sum(fits[t, h], inside[t, h]) == count[t]
    one_ring = gp.Equation(m, "one_ring", domain=h, description="meaning of single")
    one_ring[h] = gp.Sum(fits[t, h], inside[t, h]) <= 1 + gp.Sum(t, count[t]) * (
        1 - single[h]
    )
    fill = gp.Equation(m, "fill", domain=h, description="meaning of share")
    fill[h] = gp.Sum(fits[t, h], area[t] * inside[t, h]) <= room[h] * (
        share + single[h]
    )
    limit_fill = gp.Equation(m, "limit_fill", domain=h, description="enough space")
    limit_fill[h] = gp.Sum(fits[t, h], area[t] * inside[t, h]) <= room[h] * (
        largest_share[h] + single[h]
    )

    return gp.Model(
        m,
        "choice",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=share,
    )


def build_place(data: Data, kind: str, rings: list[str]) -> gp.Model:
    """Build the model that finds the places of the rings in one container."""
    m = gp.Container()
    names = [f"ring-{number}" for number in range(1, len(rings) + 1)]

    # Sets
    i = gp.Set(m, "i", records=names, description="rings")
    j = gp.Alias(m, "j", i)
    pair = gp.Set(m, "pair", domain=[i, j], description="each two rings")
    pair[i, j] = gp.Ord(i) < gp.Ord(j)

    # Parameters
    outer = gp.Parameter(
        m,
        "outer",
        domain=i,
        records=np.array(data.types.loc[rings, "outer"]),
        description="outer radius of a ring",
    )

    # Variables
    x = gp.Variable(m, "x", domain=i, description="center of a ring")
    y = gp.Variable(m, "y", domain=i, description="center of a ring")
    scale = gp.Variable(
        m, "scale", type="positive", description="size of the rings that fit"
    )

    # Equations
    apart = gp.Equation(
        m, "apart", domain=[i, j], description="two rings don't overlap"
    )
    apart[pair[i, j]] = gp.math.sqr(x[i] - x[j]) + gp.math.sqr(
        y[i] - y[j]
    ) >= gp.math.sqr(scale * (outer[i] + outer[j]))
    if kind == "rectangle":
        half_width, half_height = data.width / 2, data.height / 2
        scale.up = min(data.width, data.height) / 2 / data.types["outer"][rings].max()
        left = gp.Equation(m, "left", domain=i, description="in the rectangle")
        left[i] = x[i] - scale * outer[i] >= -half_width
        right = gp.Equation(m, "right", domain=i, description="in the rectangle")
        right[i] = x[i] + scale * outer[i] <= half_width
        bottom = gp.Equation(m, "bottom", domain=i, description="in the rectangle")
        bottom[i] = y[i] - scale * outer[i] >= -half_height
        top = gp.Equation(m, "top", domain=i, description="in the rectangle")
        top[i] = y[i] + scale * outer[i] <= half_height
    else:
        inner = data.types["inner"][kind]
        # No ring is larger than the container.
        scale.up = inner / data.types["outer"][rings].max()
        in_ring = gp.Equation(m, "in_ring", domain=i, description="in the larger ring")
        in_ring[i] = gp.math.sqr(x[i]) + gp.math.sqr(y[i]) <= gp.math.sqr(
            inner - scale * outer[i]
        )

    return gp.Model(
        m,
        "place",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MAX,
        objective=scale,
    )


def find_places(
    data: Data, kind: str, rings: list[str], random: np.random.Generator
) -> np.ndarray | None:
    """Return the centers of the rings in a container, or None if they don't fit."""
    if len(rings) == 1:
        return np.zeros((1, 2))
    model = build_place(data, kind, rings)
    m = model.container
    size = data.types["inner"].get(kind, min(data.width, data.height) / 2)
    for _ in range(STARTS):
        m["x"].setRecords(random.uniform(-size, size, len(rings)) / 2)
        m["y"].setRecords(random.uniform(-size, size, len(rings)) / 2)
        m["scale"].l = 0.5
        model.solve(solver="CONOPT", options=gp.Options(time_limit=60))
        found = model.status in (
            gp.ModelStatus.OptimalLocal,
            gp.ModelStatus.OptimalGlobal,
        )
        if found and model.objective_value >= 1 - TOLERANCE:
            return np.column_stack([m["x"].toDense(), m["y"].toDense()])
    return None


def solve(data: Data) -> Packing:
    """Find a packing, and use one rectangle more when it doesn't work."""
    random = np.random.default_rng(1)
    rectangles = get_lower_bound(data)
    # The largest share for each kind of container. It decreases when rings don't fit.
    limit = dict.fromkeys(["rectangle", *data.types.index], 0.9)
    known = {}
    while True:
        containers = get_containers(data, rectangles)
        choice = build_choice(data, containers, limit)
        options = gp.Options(relative_optimality_gap=0.01, time_limit=30)
        choice.solve(solver="CPLEX", options=options)
        if choice.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
            rectangles += 1
            continue

        contents = {container: [] for container in containers.index}
        for (kind, container), number in choice.container["inside"].toDict().items():
            contents[container] += [kind] * round(number)
        contents = {name: rings for name, rings in contents.items() if rings}
        places = {}
        for container, rings in contents.items():
            kind = containers["kind"][container]
            key = kind, *rings
            if key not in known:
                known[key] = find_places(data, kind, rings, random)
            if known[key] is None:
                filled = (math.pi * data.types["outer"][rings] ** 2).sum()
                share = filled / containers["room"][container]
                limit[kind] = min(limit[kind], share - 0.001)
            places[container] = known[key]
        if all(place is not None for place in places.values()):
            return Packing(containers, contents, places)


def get_lower_bound(data: Data) -> int:
    """Return how many rectangles have the area of the rings without their holes."""
    types = data.types
    area = math.pi * types["count"] * (types["outer"] ** 2 - types["inner"] ** 2)
    return math.ceil(area.sum() / (data.width * data.height))


def main() -> None:
    data = load(*sys.argv[1:2])
    packing = solve(data)
    rectangles = (packing.containers["kind"] == "rectangle").sum()
    print(f"Rectangles: {rectangles}, at least {get_lower_bound(data)} are needed")
    for container, rings in packing.contents.items():
        text = ", ".join(f"{number} {kind}" for kind, number in Counter(rings).items())
        print(f"{container} has {text}")


if __name__ == "__main__":
    main()
