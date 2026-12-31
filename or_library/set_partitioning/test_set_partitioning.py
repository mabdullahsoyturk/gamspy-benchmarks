import gamspy as gp
import pytest

from common.reference import Published
from or_library.set_partitioning.data_loader import load
from or_library.set_partitioning.gamspy_model import build_model

MIPLIB = "MIPLIB 2017, https://miplib.zib.de/instance_details_"
LEVINE = "Levine (1994), Table 2.1, https://www.osti.gov/biblio/10161119"
LP = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/lpopt.txt, lspp values"


def solve(name: str, relax: bool = False) -> gp.Model:
    model = build_model(load(name), relax)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def test_parser():
    data = load("sppnw41")
    assert (len(data.rows), len(data.costs), len(data.covers)) == (17, 197, 740)
    # The first line of columns is 2259 5 1 3 4 8 10: cost, number of rows, rows.
    assert data.costs["cost"].tolist()[:3] == [2259, 3309, 4497]
    assert data.covers.query("column == 1")["row"].tolist() == [1, 3, 4, 8, 10]


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("sppnw41", Published(11307, LEVINE, integer=True)),
        pytest.param(
            "sppnw04",
            Published(16862, f"{MIPLIB}nw04.html", integer=True),
            marks=pytest.mark.download,
        ),
        pytest.param(
            "sppaa04",
            Published(26374, f"{MIPLIB}air05.html", integer=True),
            marks=pytest.mark.download,
        ),
    ],
)
def test_set_partitioning(name, reference):
    model = solve(name)
    assert reference.matches(model.objective_value)

    data = load(name)
    choose = model.container["choose"].records
    chosen = choose[choose["level"] > 0.5]["j"].astype(int)
    covered = data.covers[data.covers["column"].isin(chosen)]["row"]
    assert sorted(covered) == data.rows  # every row exactly once
    cost = data.costs.set_index("column")["cost"]
    assert cost[chosen].sum() == reference.value


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("scp51", 365.77113),
        ("scp52", 441.68704),
        ("scp53", 376.25957),
        ("scp54", 361.00461),
        ("scp55", 384.25652),
        ("scp56", 360.66296),
        ("scp57", 436.67970),
        ("scp58", 416.13237),
        ("scp59", 432.37168),
        ("scp510", 448.11734),
        ("scp61", 298.63603),
        ("scp62", 313.91211),
        ("scp63", 315.26256),
        ("scp64", 302.47962),
        ("scp65", 337.73575),
    ],
)
def test_lp_relaxation(name, value):
    model = solve(name, relax=True)
    assert Published(value, LP).matches(model.objective_value)
