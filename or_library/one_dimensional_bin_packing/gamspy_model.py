"""One-dimensional bin packing: pack all items into as few bins as possible."""

import sys
from collections import Counter

import gamspy as gp

from or_library.one_dimensional_bin_packing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    positions = sorted({0, *data.places["end"]})
    p = gp.Set(m, "p", records=positions, description="positions in a bin")
    q = gp.Alias(m, "q", p)
    s = gp.Set(m, "s", records=data.items["size"], description="item sizes")
    places = gp.Set(
        m,
        "places",
        domain=[p, s, q],
        records=data.places,
        description="an item of size s can lie between positions p and q",
    )

    # Parameters
    count = gp.Parameter(
        m, "count", domain=s, records=data.items, description="items of size s"
    )

    # Variables
    pack = gp.Variable(
        m,
        "pack",
        type="integer",
        domain=[p, s, q],
        description="number of bins with an item of size s between p and q",
    )

    # Equations
    pack_all = gp.Equation(m, "pack_all", domain=s, description="all items are packed")
    pack_all[s] = gp.Sum(places[p, s, q], pack[p, s, q]) == count[s]

    # An item can only start where another item ends, or at the start of the bin.
    no_gaps = gp.Equation(
        m,
        "no_gaps",
        domain=p,
        description="at most as many items start at p as end there",
    )
    no_gaps[p].where[~p.sameAs("0")] = gp.Sum(places[p, s, q], pack[p, s, q]) <= gp.Sum(
        places[q, s, p], pack[q, s, p]
    )

    # Objective: each bin has exactly one item that starts at position 0.
    bins = gp.Sum(places["0", s, q], pack["0", s, q])

    return gp.Model(
        m,
        "bin_packing",
        equations=[pack_all, no_gaps],
        problem="MIP",
        sense="min",
        objective=bins,
    )


def get_bins(model: gp.Model) -> list[list[int]]:
    """Return the item sizes in each bin."""
    pack = model.container["pack"].records
    left: dict[int, Counter] = {}  # items that aren't in a bin yet, by position
    for start, size, level in zip(pack["p"], pack["s"], pack["level"], strict=True):
        if level > 0.5:
            left.setdefault(int(start), Counter())[int(size)] += round(level)

    # At each position, at least as many items end as start. So this uses all items.
    bins = []
    while left[0].total() > 0:
        content: list[int] = []
        while left.get(sum(content), Counter()).total() > 0:
            sizes = left[sum(content)]
            size = max(+sizes)
            sizes[size] -= 1
            content.append(size)
        bins.append(content)
    return bins


def main(name: str = "binpack1-u120_11") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: {model.objective_value:.0f} bins")
    for number, sizes in enumerate(get_bins(model), start=1):
        # The loader multiplies all sizes by 10 to get integers.
        print(f"Bin {number}:", *(f"{size / 10:g}" for size in sizes))


if __name__ == "__main__":
    main(*sys.argv[1:])
