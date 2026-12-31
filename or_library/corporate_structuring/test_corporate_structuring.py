from itertools import product

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Published
from or_library.corporate_structuring.data_loader import RULES, Data, load, parse
from or_library.corporate_structuring.gamspy_model import build_model, get_owners

SOURCE = "CO-Bench, Corporate structuring"
LARGE = [pytest.mark.download, pytest.mark.full_license]
# Not every problem has countries with each of the rules.
pytestmark = pytest.mark.filterwarnings(
    "ignore::gamspy.exceptions.EmptyEquationWarning"
)


def get_received(data: Data, owners: dict[int, int]) -> float:
    """Check the structure without the model, and return what reaches the top."""
    table = data.countries.set_index("country")
    rates = data.withholding.set_index(["start", "end"])["rate"]
    needed = set(table.index[table["profit"] > 0]) - {data.target}
    assert needed <= set(owners)
    seen = set()

    def collect(country: int) -> tuple[float, float]:
        """Return the money of a country after taxes, and the profits it comes from."""
        assert country not in seen
        seen.add(country)
        row = table.loc[country]
        parts = []
        for child in [c for c, owner in owners.items() if owner == country]:
            money, source = collect(child)
            parts.append((money * (1 - rates[child, country]), source))
        income, sources = sum(a for a, _ in parts), sum(b for _, b in parts)
        rest = 1 - row["foreign_rate"]
        left = {
            "exemption": income,
            "deduction": rest * income,
            "credit by source": sum(min(a, rest * b) for a, b in parts),
            "worldwide credit": min(income, rest * sources),
        }[row["rule"]]
        own = row["profit"]
        return own * (1 - row["domestic_rate"]) + left, own + sources

    money, source = collect(data.target)
    # Every country is below the parent company, so there are no circles.
    assert seen == set(owners) | {data.target}
    assert source == pytest.approx(table["profit"].sum())
    return money


def find_best(data: Data) -> float:
    """Return the best result, without the model, by trying all structures."""
    choices = []
    for country, profit in data.countries[["country", "profit"]].itertuples(
        index=False
    ):
        if country == data.target:
            continue
        owners = [c for c in data.countries["country"] if c != country]
        # None means that the country isn't in the structure.
        choices.append([(country, c) for c in owners + [None] * (profit == 0)])
    best = 0.0
    for choice in product(*choices):
        owners = {country: owner for country, owner in choice if owner}
        if all(leads_up(country, owners, data.target) for country in owners):
            best = max(best, get_received(data, owners))
    return best


def leads_up(country: int, owners: dict[int, int], target: int) -> bool:
    for _ in range(len(owners)):
        country = owners.get(country, country)
    return country == target


def make_random(seed: int) -> Data:
    """Return a problem with 5 countries. Country 1 is the target, 5 has no profit.

    Direct dividends to the target have high taxes, so detours are often better.
    """
    random = np.random.default_rng(seed)
    countries = pd.DataFrame(
        {
            "country": range(1, 6),
            "rule": random.choice(list(RULES.values()), 5),
            "foreign_rate": random.choice([0, 0.1, 0.2, 0.3, 0.4], 5),
            "domestic_rate": random.choice([0.05, 0.1, 0.3, 0.4], 5),
            "profit": [*random.choice([50.0, 100.0, 200.0, 400.0], 4), 0.0],
        }
    )
    rates = random.choice([0, 0, 0.05, 0.1, 0.3], (5, 5))
    rates[1:4, 0] = random.choice([0.2, 0.3, 0.35], 3)
    np.fill_diagonal(rates, 0)
    pairs = [(i + 1, j + 1, rates[i, j]) for i in range(5) for j in range(5)]
    withholding = pd.DataFrame(pairs, columns=["start", "end", "rate"])
    return Data(1, countries, withholding)


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("tax1")
    assert data.target == 9
    assert data.countries.iloc[6].tolist() == [
        *(7, "credit by source", 0, 0.35, 102),
    ]
    rates = data.withholding.set_index(["start", "end"])["rate"]
    assert (len(rates), rates[2, 3], rates[4, 9], rates[9, 4]) == (
        100,
        0.32,
        0.05,
        0.05,
    )


def test_wrong_file():
    text = "2 1 1 0 0.3 100 4 0.2 0.3 0 0 0.1 0.2 0"
    assert parse(text).target == 1
    assert parse(text).countries["rule"].tolist() == ["exemption", "worldwide credit"]
    with pytest.raises(ValueError, match="number of values"):
        parse(text + " 1")


@pytest.mark.parametrize(
    ("rule", "left"),
    [
        # Two dividends come from a profit of 100 each. After all taxes in their
        # countries, 90 and 60 arrive. The foreign rate is 30%.
        ("exemption", 150),
        ("deduction", 0.7 * 150),
        ("credit by source", 70 + 60),
        ("worldwide credit", 0.7 * 200),
    ],
)
def test_rules(rule, left):
    countries = pd.DataFrame(
        [
            (1, rule, 0.3, 0.3, 0),
            (2, "deduction", 0, 0, 100),
            (3, "deduction", 0, 0, 100),
        ],
        columns=["country", "rule", "foreign_rate", "domestic_rate", "profit"],
    )
    # Dividends between countries 2 and 3 lose everything.
    rates = [0, 0, 0, 0.1, 0, 1, 0.4, 1, 0]
    pairs = [(i, j) for i in (1, 2, 3) for j in (1, 2, 3)]
    withholding = pd.DataFrame(pairs, columns=["start", "end"]).assign(rate=rates)
    data = Data(1, countries, withholding)
    assert get_received(data, {2: 1, 3: 1}) == pytest.approx(left)
    assert solve(build_model(data)) == pytest.approx(left)


# Together, these problems catch a model without any one of its rules.
@pytest.mark.parametrize("seed", [6, 500, 657, 3004])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    best = find_best(data)
    assert solve(model) == pytest.approx(best)
    assert get_received(data, get_owners(model)) == pytest.approx(best)


@pytest.mark.parametrize(
    ("name", "received"),
    [
        ("tax1", 647.51),
        pytest.param("tax2", 2153.45, marks=pytest.mark.download),
        pytest.param("tax4", 3491.62, marks=LARGE),
        pytest.param("tax5", 5435.79, marks=LARGE),
        pytest.param("tax10", 455, marks=pytest.mark.download),
    ],
)
def test_published(name, received):
    data = load(name)
    model = build_model(data)
    reference = Published(received, SOURCE)
    assert reference.matches(solve(model))
    assert reference.matches(get_received(data, get_owners(model)))
