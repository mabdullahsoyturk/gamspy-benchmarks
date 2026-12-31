"""Corporate structuring: send profits to the parent company with the lowest taxes."""

import sys

import gamspy as gp

from or_library.corporate_structuring.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    countries = data.countries

    # Sets
    i = gp.Set(m, "i", records=countries["country"], description="countries")
    j = gp.Alias(m, "j", i)

    def add_rule(name: str, rule: str) -> gp.Set:
        records = countries.loc[countries["rule"] == rule, "country"]
        return gp.Set(m, name, domain=i, records=records, description=f"rule: {rule}")

    deduction = add_rule("deduction", "deduction")
    by_source = add_rule("by_source", "credit by source")
    worldwide = add_rule("worldwide", "worldwide credit")
    target = gp.Set(
        m,
        "target",
        domain=i,
        records=[data.target],
        description="country of the parent company",
    )
    arc = gp.Set(m, "arc", domain=[i, j], description="possible links")
    arc[i, j] = (i.val != j.val) & ~target[i]

    # Parameters
    def add_parameter(name: str, description: str) -> gp.Parameter:
        records = countries[["country", name]]
        return gp.Parameter(m, name, domain=i, records=records, description=description)

    profit = add_parameter("profit", "own profit of a country")
    domestic_rate = add_parameter("domestic_rate", "tax rate for the own profit")
    foreign_rate = add_parameter("foreign_rate", "tax rate for foreign income")
    withholding = gp.Parameter(
        m,
        "withholding",
        domain=[i, j],
        records=data.withholding,
        description="withholding tax rate for dividends from i to j",
    )

    # Variables
    link = gp.Variable(
        m,
        "link",
        type="binary",
        domain=[i, j],
        description="1 if country i pays its dividend to country j",
    )
    source = gp.Variable(
        m,
        "source",
        type="positive",
        domain=[i, j],
        description="profits before all taxes that a dividend comes from",
    )
    dividend = gp.Variable(
        m,
        "dividend",
        type="positive",
        domain=[i, j],
        description="dividend from country i to country j",
    )
    kept = gp.Variable(
        m,
        "kept",
        type="positive",
        domain=[i, j],
        description="part of the dividend that is left after the taxes for it",
    )

    # Equations
    pay_one = gp.Equation(
        m, "pay_one", domain=i, description="a country with profit has one owner"
    )
    pay_one[i].where[~target[i] & (profit[i] > 0)] = gp.Sum(arc[i, j], link[i, j]) == 1
    pay_at_most_one = gp.Equation(
        m, "pay_at_most_one", domain=i, description="other countries are optional"
    )
    pay_at_most_one[i].where[~target[i] & (profit[i] == 0)] = (
        gp.Sum(arc[i, j], link[i, j]) <= 1
    )
    add_sources = gp.Equation(
        m, "add_sources", domain=i, description="own profit and those from below"
    )
    add_sources[i].where[~target[i]] = gp.Sum(arc[i, j], source[i, j]) == (
        profit[i] + gp.Sum(arc[j, i], source[j, i])
    )
    use_link = gp.Equation(
        m, "use_link", domain=[i, j], description="profits only move along links"
    )
    use_link[arc[i, j]] = source[i, j] <= countries["profit"].sum() * link[i, j]
    limit_dividend = gp.Equation(
        m, "limit_dividend", domain=[i, j], description="taxes only reduce the money"
    )
    limit_dividend[arc[i, j]] = dividend[i, j] <= source[i, j]
    pay_dividend = gp.Equation(
        m,
        "pay_dividend",
        domain=i,
        description="a country pays out only money that it has",
    )
    pay_dividend[i].where[~target[i]] = gp.Sum(arc[i, j], dividend[i, j]) <= (
        (1 - domestic_rate[i]) * profit[i] + gp.Sum(arc[j, i], kept[j, i])
    )

    # Taxes for a dividend
    withhold = gp.Equation(m, "withhold", domain=[i, j], description="withholding tax")
    withhold[arc[i, j]] = kept[i, j] <= (1 - withholding[i, j]) * dividend[i, j]
    deduct = gp.Equation(
        m,
        "deduct",
        domain=[i, j],
        description="deduction: tax on what is left after the withholding tax",
    )
    deduct[i, j].where[arc[i, j] & deduction[j]] = (
        kept[i, j] <= (1 - foreign_rate[j]) * (1 - withholding[i, j]) * dividend[i, j]
    )
    credit_by_source = gp.Equation(
        m,
        "credit_by_source",
        domain=[i, j],
        description="credit by source: total tax of at least the foreign rate",
    )
    credit_by_source[i, j].where[arc[i, j] & by_source[j]] = (
        kept[i, j] <= (1 - foreign_rate[j]) * source[i, j]
    )
    credit_worldwide = gp.Equation(
        m,
        "credit_worldwide",
        domain=j,
        description="worldwide credit: the same for all dividends together",
    )
    credit_worldwide[worldwide[j]] = gp.Sum(arc[i, j], kept[i, j]) <= (
        1 - foreign_rate[j]
    ) * gp.Sum(arc[i, j], source[i, j])

    return gp.Model(
        m,
        "structure",
        equations=m.getEquations(),
        problem="MIP",
        sense="max",
        objective=gp.Sum(
            target[i],
            (1 - domestic_rate[i]) * profit[i] + gp.Sum(arc[j, i], kept[j, i]),
        ),
    )


def get_owners(model: gp.Model) -> dict[int, int]:
    """Return the country to which each country pays its dividend."""
    m = model.container
    links = {int(i): int(j) for (i, j), v in m["link"].toDict().items() if v > 0.5}
    owners = {}
    # Follow the money up from every country with profit. Other links have no effect,
    # because nothing from them can reach the parent company.
    for name, profit in m["profit"].toDict().items():
        country = int(name)
        while profit > 0 and country in links and country not in owners:
            owners[country] = links[country]
            country = links[country]
    return owners


def main(name: str = "tax1") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    total = data.countries["profit"].sum()
    print(
        f"{name}: {model.objective_value:.2f} of {total:.0f} reach the parent company"
    )
    for country, owner in get_owners(model).items():
        print(f"  country {country} pays to country {owner}")


if __name__ == "__main__":
    main(*sys.argv[1:])
