"""Social accounting matrix balancing: the most likely amounts that add up."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.social_accounting_matrix.data_loader import Data, load

# Possible errors in standard errors, and how likely each one is
TOTAL_ERRORS = pd.Series(1 / 7, index=[-3, -2, -1, 0, 1, 2, 3])
PRODUCT_ERRORS = pd.Series(
    [1 / 162, 16 / 81, 48 / 81, 16 / 81, 1 / 162], index=[-3, -1.5, 0, 1.5, 3]
)
CELL_ERRORS = pd.Series([1 / 18, 16 / 18, 1 / 18], index=[-3, 0, 3])


# Cells that the domestic products consist of, and whether they are added or subtracted
PRODUCTS = [
    ("factor-cost", "factors", "activities", 1),
    ("market-price", "factors", "activities", 1),
    ("market-price", "government", "activities", 1),
    ("market-price", "government", "goods", 1),
    ("market-price", "activities", "government", -1),
]


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    matrix = data.matrix

    # Sets
    i = gp.Set(m, "i", records=matrix.index, description="accounts")
    j = gp.Alias(m, "j", i)
    trusted = gp.Set(
        m,
        "trusted",
        domain=i,
        records=data.trusted_shares,
        description="accounts whose shares are known",
    )
    g = gp.Set(
        m, "g", records=["factor-cost", "market-price"], description="domestic products"
    )

    def error_set(name: str, errors: pd.Series) -> tuple[gp.Set, ...]:
        """Create the possible errors with their sizes and chances."""
        labels = [f"{error:+}" for error in errors.index]
        s = gp.Set(m, name, records=labels, description="possible errors")
        size = gp.Parameter(
            m,
            f"{name}_size",
            domain=s,
            records=list(zip(labels, errors.index, strict=True)),
            description="size in standard errors",
        )
        expected = gp.Parameter(
            m,
            f"{name}_expected",
            domain=s,
            records=list(zip(labels, errors, strict=True)),
            description="expected chance of the error",
        )
        return s, size, expected

    a, total_size, total_expected = error_set("total_errors", TOTAL_ERRORS)
    b, product_size, product_expected = error_set("product_errors", PRODUCT_ERRORS)
    c, cell_size, cell_expected = error_set("cell_errors", CELL_ERRORS)

    # Parameters
    old_flow = gp.Parameter(
        m,
        "old_flow",
        domain=[i, j],
        records=matrix,
        uels_on_axes=True,
        description="amount that i gets from j",
    )
    old_share = gp.Parameter(
        m,
        "old_share",
        domain=[i, j],
        records=matrix / matrix.sum(),
        uels_on_axes=True,
        description="part of the money of j that i gets",
    )
    old_total = gp.Parameter(
        m,
        "old_total",
        domain=i,
        records=(matrix.sum() + matrix.sum(axis=1)) / 2,
        description="average of what the account gets and pays",
    )
    known = gp.Set(m, "known", domain=[i, j], description="cells that aren't empty")
    known[i, j] = old_flow[i, j] != 0
    part = gp.Parameter(
        m,
        "part",
        domain=[g, i, j],
        records=PRODUCTS,
        description="1 if the cell is added to the product, -1 if it is subtracted",
    )
    old_product = gp.Parameter(m, "old_product", domain=g, description="old product")
    old_product[g] = gp.Sum([i, j], part[g, i, j] * old_flow[i, j])

    # Variables
    flow = gp.Variable(m, "flow", domain=[i, j], description="corrected amount")
    flow.l[i, j] = old_flow[i, j]
    total = gp.Variable(m, "total", domain=i, description="corrected total")
    total.l[i] = old_total[i]
    total_chance = gp.Variable(
        m, "total_chance", domain=[i, a], description="chance of an error of a total"
    )
    product_chance = gp.Variable(
        m,
        "product_chance",
        domain=[g, b],
        description="chance of an error of a product",
    )
    cell_chance = gp.Variable(
        m, "cell_chance", domain=[i, j, c], description="chance of an error of a cell"
    )
    for chance in (total_chance, product_chance, cell_chance):
        chance.lo[...] = 0
        chance.up[...] = 1
    total_chance.l[i, a] = total_expected[a]
    product_chance.l[g, b] = product_expected[b]
    cell_chance.l[i, j, c] = cell_expected[c]

    # Equations
    gets = gp.Equation(m, "gets", domain=i, description="sum of what an account gets")
    gets[i] = gp.Sum(known[i, j], flow[i, j]) == total[i]
    pays = gp.Equation(m, "pays", domain=j, description="sum of what an account pays")
    pays[j] = gp.Sum(known[i, j], flow[i, j]) == total[j]

    total_error = gp.Equation(
        m, "total_error", domain=i, description="the total has an error"
    )
    total_error[i] = total[i] == old_total[i] * (
        1 + data.total_error * gp.Sum(a, total_chance[i, a] * total_size[a])
    )
    product_error = gp.Equation(
        m, "product_error", domain=g, description="the domestic product has an error"
    )
    product_error[g] = gp.Sum(known[i, j], part[g, i, j] * flow[i, j]) == old_product[
        g
    ] * (1 + data.product_error * gp.Sum(b, product_chance[g, b] * product_size[b]))
    error = data.cell_error * gp.Sum(c, cell_chance[i, j, c] * cell_size[c])
    flow_error = gp.Equation(
        m, "flow_error", domain=[i, j], description="the amount has an error"
    )
    flow_error[i, j].where[known[i, j] & ~trusted[j]] = (
        flow[i, j] == old_flow[i, j] + gp.math.abs(old_flow[i, j]) * error
    )
    share_error = gp.Equation(
        m, "share_error", domain=[i, j], description="the share has an error"
    )
    share_error[i, j].where[known[i, j] & trusted[j]] = (
        flow[i, j] == old_share[i, j] * gp.math.exp(error) * total[j]
    )

    one_total_error = gp.Equation(
        m, "one_total_error", domain=i, description="the chances sum to 1"
    )
    one_total_error[i] = gp.Sum(a, total_chance[i, a]) == 1
    one_product_error = gp.Equation(
        m, "one_product_error", domain=g, description="the chances sum to 1"
    )
    one_product_error[g] = gp.Sum(b, product_chance[g, b]) == 1
    one_cell_error = gp.Equation(
        m, "one_cell_error", domain=[i, j], description="the chances sum to 1"
    )
    one_cell_error[i, j].where[known[i, j]] = gp.Sum(c, cell_chance[i, j, c]) == 1

    # Objective: change the expected chances as little as possible
    surprise = (
        gp.Sum([i, a], gp.math.centropy(total_chance[i, a], total_expected[a]))
        + gp.Sum([g, b], gp.math.centropy(product_chance[g, b], product_expected[b]))
        + gp.Sum(
            gp.Domain(i, j, c).where[known[i, j]],
            gp.math.centropy(cell_chance[i, j, c], cell_expected[c]),
        )
    )
    return gp.Model(
        m,
        "social_accounting_matrix",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=surprise,
    )


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve()

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimal solution found: {model.status.name}")

    print(f"Cross entropy: {model.objective_value:.6f}")
    flow = pd.Series(model.container["flow"].toDict()).unstack()
    flow = 1000 * flow.loc[data.matrix.index, data.matrix.columns]
    print(flow.to_string(float_format="{:,.1f}".format, na_rep=""))


if __name__ == "__main__":
    main()
