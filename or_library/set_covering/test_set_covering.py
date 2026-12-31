import gamspy as gp
import pytest

from common.reference import Proven, Published
from or_library.set_covering.data_loader import load
from or_library.set_covering.gamspy_model import build_model

OPTIMAL = "Beasley (2023), Tables 2 and 3, https://arxiv.org/abs/2207.03248v4"
LP = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/lpopt.txt, lscp values"


def solve(name: str, relax: bool = False) -> gp.Model:
    model = build_model(load(name), relax)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def test_parser():
    data = load("scp41")
    assert (len(data.rows), len(data.costs), len(data.covers)) == (200, 1000, 4009)
    costs = data.costs.set_index("column")["cost"]
    assert (costs[1], costs[13], costs[1000]) == (1, 2, 100)
    first_row = data.covers.query("row == 1")["column"].tolist()
    assert first_row == [
        91,
        214,
        230,
        289,
        351,
        416,
        488,
        491,
        518,
        567,
        720,
        721,
        735,
        753,
        768,
        928,
        990,
    ]


def test_optimal_value():
    assert Published(429, OPTIMAL, integer=True).matches(solve("scp41").objective_value)


@pytest.mark.download
def test_optimal_value_of_a_larger_instance():
    assert Published(29, OPTIMAL, integer=True).matches(
        solve("scpnre1").objective_value
    )


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("scp51", 251.225),
        ("scp52", 299.76111),
        ("scp54", 240.5),
        ("scp55", 211),
        ("scp56", 212.5),
        ("scp57", 291.77778),
        ("scp59", 279),
        ("scp61", 133.13960),
        ("scp62", 140.45652),
        ("scp63", 140.13402),
        ("scp64", 129),
        ("scp65", 153.35287),
    ],
)
def test_lp_relaxation(name, value):
    assert Published(value, LP).matches(solve(name, relax=True).objective_value)


# lpopt.txt is wrong for these three. See the README.
@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "value"), [("scp53", 226), ("scp58", 287), ("scp510", 265)]
)
def test_lp_relaxation_where_the_published_value_is_wrong(name, value):
    reference = Proven(value, "solved with CPLEX and HiGHS")
    assert reference.matches(solve(name, relax=True).objective_value)
