"""Distillation sequence design: choose the columns that separate a mixture.

Each column splits a mixture into a light part (top) and a heavy part (bottom). The
split is complete, so the flows and the cost of a column don't depend on the other
columns. We first find how much vapor each possible column needs, and then choose the
columns.
"""

import sys

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.distillation_sequence_design.data_loader import Data, load


def list_columns(data: Data) -> pd.DataFrame:
    """List all possible columns with the mixture, its top and its bottom."""
    names = "".join(data.components.index)
    rows = [
        (names[start:cut], names[cut:end])
        for start in range(len(names))
        for end in range(start + 2, len(names) + 1)
        for cut in range(start + 1, end)
    ]
    table = pd.DataFrame(rows, columns=["top", "bottom"])
    table["mixture"] = table["top"] + table["bottom"]
    return table.set_index(table["top"] + "/" + table["bottom"])


def build_vapor_model(data: Data) -> gp.Model:
    """Build the model that finds the vapor in each possible column."""
    m = gp.Container()
    columns = list_columns(data)

    # Sets
    i = gp.Set(m, "i", records=data.components.index, description="components")
    c = gp.Set(m, "c", records=columns.index, description="possible columns")
    top, bottom = (
        gp.Set(
            m,
            part,
            domain=[c, i],
            records=[(name, x) for name, parts in columns[part].items() for x in parts],
            description=f"components that leave at the {part}",
        )
        for part in ("top", "bottom")
    )

    # Parameters
    volatility = gp.Parameter(
        m, "volatility", domain=i, records=data.components["volatility"]
    )
    flow = gp.Parameter(
        m,
        "flow",
        domain=i,
        records=data.feed * data.components["share"],
        description="in hundreds of kmol in an hour",
    )

    # Variables
    root = gp.Variable(
        m, "root", domain=c, description="of the equation of Underwood for the feed"
    )
    # The root is between the two components that the column separates.
    low = gp.Smax(bottom[c, i], volatility[i])
    high = gp.Smin(top[c, i], volatility[i])
    root.lo[c] = low + 0.001 * (high - low)
    root.up[c] = high - 0.001 * (high - low)
    root.l[c] = (low + high) / 2
    vapor = gp.Variable(
        m, "vapor", domain=c, description="in hundreds of kmol in an hour"
    )

    # Equations
    def underwood(part: gp.Set) -> gp.Expression:
        term = volatility[i] * flow[i] / (volatility[i] - root[c])
        return gp.Sum(part[c, i], term)

    find_root = gp.Equation(m, "find_root", domain=c)
    find_root[c] = underwood(top) + underwood(bottom) == 0
    find_vapor = gp.Equation(m, "find_vapor", domain=c)
    find_vapor[c] = vapor[c] == data.reflux * underwood(top)

    return gp.Model(
        m, "vapor_model", equations=m.getEquations(), problem=gp.Problem.CNS
    )


def find_costs(data: Data, vapor: pd.Series) -> pd.DataFrame:
    """Compute the parts of the cost of each column in 10,000 $ in a year."""
    columns = list_columns(data)
    parts = data.components
    share = parts["share"]

    def mean_heat(mixture: str) -> float:
        return np.average(parts["heat"][list(mixture)], weights=share[list(mixture)])

    # An hour with 100 kmol of vapor and a heat of 1 kJ/mol is 0.1 GJ.
    heat = vapor * 0.1 * data.hours * data.heat_factor / 1e4
    steam = data.steam_price * columns["bottom"].map(mean_heat)
    water = data.water_price * columns["top"].map(mean_heat)

    # Size of the columns: the equation of Fenske for the trays, and the area in m2
    light = parts["volatility"][columns["top"].str[-1]].to_numpy()
    heavy = parts["volatility"][columns["bottom"].str[0]].to_numpy()
    purity = np.log(data.recovery**2 / (1 - data.recovery) ** 2)
    trays = data.tray_factor * purity / np.log(light / heavy)
    weight = share @ parts["weight"]
    vapor_density = weight * data.pressure / data.gas_constant / data.temperature
    speed = data.speed_factor * np.sqrt(data.liquid_density * vapor_density)
    area = 100 * vapor * weight / speed
    volume = area * (data.tray_height * trays + data.extra_height)
    shell = data.shell_factor * (data.shell_volume * volume + data.shell_fixed)
    each_tray = data.tray_cost_factor * np.polynomial.Polynomial(data.tray_cost)(area)

    return pd.DataFrame(
        {
            "energy": heat * (steam + water),
            "shell": shell / 1e4,
            "trays": trays * each_tray / 1e4,
            "exchangers": 2 * data.exchanger_cost / 1e4,
        }
    )


def build_model(data: Data, cost: pd.Series) -> gp.Model:
    """Build the model that chooses the columns."""
    m = gp.Container()
    columns = list_columns(data)
    makes = [
        (name, part)
        for name, parts in columns[["top", "bottom"]].iterrows()
        for part in parts
        if len(part) > 1
    ]

    # Sets
    s = gp.Set(m, "s", records=columns["mixture"].unique(), description="mixtures")
    feed = gp.Set(m, "feed", domain=s, records=["".join(data.components.index)])
    c = gp.Set(m, "c", records=columns.index, description="possible columns")
    separates = gp.Set(
        m,
        "separates",
        domain=[c, s],
        records=list(columns["mixture"].items()),
        description="the column takes this mixture",
    )
    creates = gp.Set(
        m,
        "creates",
        domain=[c, s],
        records=makes,
        description="this mixture leaves the column",
    )

    # Parameters
    column_cost = gp.Parameter(m, "column_cost", domain=c, records=cost)

    # Variables
    use = gp.Variable(
        m, "use", type="binary", domain=c, description="1 if the column is built"
    )

    # Equations
    balance = gp.Equation(
        m, "balance", domain=s, description="one column for each mixture that exists"
    )
    balance[s] = (
        gp.Sum(separates[c, s], use[c])
        == gp.Sum(creates[c, s], use[c]) + gp.Number(1).where[feed[s]]
    )

    return gp.Model(
        m,
        "distillation_sequence_design",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(c, column_cost[c] * use[c]),
    )


def solve(data: Data) -> tuple[pd.DataFrame, gp.Model]:
    """Return the costs of all columns and the model that chooses the best ones."""
    vapor_model = build_vapor_model(data)
    vapor_model.solve(solver="CONOPT")
    if vapor_model.status not in (gp.ModelStatus.Solved, gp.ModelStatus.SolvedUnique):
        raise RuntimeError(f"No vapor flows found: {vapor_model.status.name}")
    vapor = pd.Series(vapor_model.container["vapor"].toDict())
    costs = find_costs(data, vapor)
    model = build_model(data, costs.sum(axis=1))
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    return costs, model


def main() -> None:
    costs, model = solve(load())

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:.4f} (10,000 $ in a year)")
    for column, used in model.container["use"].toDict().items():
        if used > 0.5:
            print(f"column {column}: {costs.loc[column].sum():.2f}")


if __name__ == "__main__":
    main()
