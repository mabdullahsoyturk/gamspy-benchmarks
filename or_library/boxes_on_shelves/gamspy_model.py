"""Boxes on shelves: store all products on shelves, in as few bays as possible."""

import sys

import gamspy as gp
import pandas as pd

from or_library.boxes_on_shelves.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    b = gp.Set(m, "b", records=data.bays["bay"], description="bays")
    k = gp.Set(m, "k", records=data.shelves["shelf"], description="possible shelves")
    above = gp.Alias(m, "above", k)
    p = gp.Set(m, "p", records=data.products["product"], description="products")
    o = gp.Set(
        m, "o", records=data.options["option"], description="ways to stack a product"
    )
    option_of = gp.Set(
        m,
        "option_of",
        domain=[o, p],
        records=data.options[["option", "product"]],
        description="option o stacks product p",
    )

    # Parameters. We convert all sizes from millimeters to meters.
    def read(domain: gp.Set, table: pd.DataFrame, column: str, text: str):
        key = table.columns[0]
        records = table[[key]].assign(size=table[column] / 1000)
        name = f"{key}_{column}"
        return gp.Parameter(m, name, domain=domain, records=records, description=text)

    position = read(k, data.shelves, "position", "height of shelf k in the bay")
    bay_width = read(b, data.bays, "width", "width of bay b")
    bay_height = read(b, data.bays, "height", "largest height of a shelf in bay b")
    bay_depth = read(b, data.bays, "depth", "depth of bay b")
    available = read(b, data.bays, "available_height", "largest height of boxes in b")
    width = read(o, data.options, "width", "width of option o")
    height = read(o, data.options, "height", "height of option o")
    depth = read(o, data.options, "depth", "depth of the bays that option o is for")
    space_between = data.space_between / 1000
    product_gap = data.product_gap / 1000

    # We add a gap to each product, and one to the shelf because the last product on it
    # doesn't need any.
    room = gp.Parameter(m, "room", domain=b, description="width for products and gaps")
    room[b] = bay_width[b] - data.side_gaps / 1000 + product_gap
    fits = gp.Set(
        m, "fits", domain=[o, b, k], description="option o fits on shelf k in bay b"
    )
    # The small number makes up for rounding when we add up the sizes.
    fits[o, b, k] = (
        (depth[o] == bay_depth[b])
        & (position[k] <= bay_height[b])
        & (position[k] + height[o] <= available[b] + 1e-6)
        & (width[o] + product_gap <= room[b] + 1e-6)
    )
    blocks = gp.Set(
        m,
        "blocks",
        domain=[o, k, above],
        description="option o on shelf k leaves no space for the shelf above",
    )
    blocks[o, k, above] = (position[k] < position[above]) & (
        position[k] + height[o] + space_between > position[above] + 1e-6
    )

    # Variables
    use = gp.Variable(m, "use", type="binary", domain=b, description="1 if b is used")
    shelf = gp.Variable(
        m,
        "shelf",
        type="binary",
        domain=[b, k],
        description="1 if shelf k is put up in bay b",
    )
    store = gp.Variable(
        m,
        "store",
        type="binary",
        domain=[o, b, k],
        description="1 if a product is stored as option o on shelf k in bay b",
    )

    # Equations
    store_product = gp.Equation(m, "store_product", domain=p)
    store_product[p] = (
        gp.Sum((option_of[o, p], b, k), store[o, b, k].where[fits[o, b, k]]) == 1
    )
    limit_width = gp.Equation(
        m, "limit_width", domain=[b, k], description="products fit next to each other"
    )
    limit_width[b, k] = (
        gp.Sum(fits[o, b, k], (width[o] + product_gap) * store[o, b, k])
        <= room[b] * shelf[b, k]
    )
    limit_height = gp.Equation(
        m,
        "limit_height",
        domain=[b, k, above],
        description="no product on shelf k is too high for a shelf above it",
    )
    limit_height[b, k, above].where[position[k] < position[above]] = gp.Sum(
        fits[o, b, k].where[blocks[o, k, above]],
        (width[o] + product_gap) * store[o, b, k],
    ) <= room[b] * (1 - shelf[b, above])
    use_bay = gp.Equation(
        m, "use_bay", domain=[b, k], description="only used bays have shelves"
    )
    use_bay[b, k] = shelf[b, k] <= use[b]
    # This constraint isn't needed for a correct solution, but it helps the solver.
    limit_area = gp.Equation(
        m,
        "limit_area",
        domain=b,
        description="the fronts of all products in b, with gaps, aren't too large",
    )
    limit_area[b] = (
        gp.Sum(
            fits[o, b, k],
            (width[o] + product_gap) * (height[o] + space_between) * store[o, b, k],
        )
        <= room[b] * (available[b] + space_between) * use[b]
    )

    equations = [store_product, limit_width, limit_height, use_bay, limit_area]
    if len(data.bays) > 1:
        in_order = gp.Equation(
            m,
            "in_order",
            domain=b,
            description="bay b is only used if the one before is",
        )
        in_order[b].where[b.val > 1] = use[b] <= use[b - 1]
        equations.append(in_order)

    return gp.Model(
        m,
        "boxes_on_shelves",
        equations=equations,
        problem="MIP",
        sense="min",
        objective=gp.Sum(b, use[b]),
    )


def get_storage(model: gp.Model, data: Data) -> pd.DataFrame:
    """Return the bay, the shelf, its position and the stack of each product."""
    records = model.container["store"].records
    stored = records.loc[records["level"] > 0.5, ["o", "b", "k"]].astype(int)
    stored.columns = ["option", "bay", "shelf"]
    stored = stored.merge(data.options).merge(data.shelves)
    columns = ["bay", "position", "product", "width", "height"]
    return stored.sort_values(columns)[columns].reset_index(drop=True)


def main(name: str = "baytp1-48") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: bays used: {model.objective_value:.0f}")
    print(get_storage(model, data).to_string(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
