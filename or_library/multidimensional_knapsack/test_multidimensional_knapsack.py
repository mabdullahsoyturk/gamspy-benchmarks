import gamspy as gp
import pytest

from common.reference import Published
from or_library.multidimensional_knapsack.data_loader import load, load_file
from or_library.multidimensional_knapsack.gamspy_model import build_model, get_chosen

FILES = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files"


def test_parser():
    problems = load_file("mknap1")
    assert list(problems) == ["1", "2", "3", "4", "5", "6", "7"]

    data = problems["1"]
    assert data.profits["profit"].tolist() == [100, 600, 1200, 2400, 500, 2000]
    assert data.capacities["capacity"].tolist() == [
        80,
        96,
        20,
        36,
        44,
        48,
        10,
        18,
        22,
        24,
    ]
    usage = data.usage.set_index(["resource", "item"])["amount"]
    assert usage[3].tolist() == [3, 6, 4, 18, 6, 4]


@pytest.mark.parametrize("name", ["mknap1", "mknap1-0", "mknap1-8", "mknap1-x"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="mknap1-"):
        load(name)


@pytest.mark.parametrize(
    ("name", "best", "source"),
    [
        ("mknap1-1", 3800, "mknap1.txt"),
        ("mknap1-2", 8706.1, "mknap1.txt"),
        ("mknap1-3", 4015, "mknap1.txt"),
        ("mknap1-4", 6120, "mknap1.txt"),
        ("mknap1-5", 12400, "mknap1.txt"),
        ("mknap1-6", 10618, "mknap1.txt"),
        ("mknap1-7", 16537, "mknap1.txt"),
        *(
            pytest.param(name, best, source, marks=pytest.mark.download)
            for name, best, source in [
                ("mknap2-WEING1", 141278, "mknap2.txt"),
                ("mknap2-SENTO1", 7772, "mknap2.txt"),
                ("mknap2-PB7", 1035, "mknap2.txt"),
                ("mknapcb1-1", 24381, "mkcbres.txt"),
                ("mknapcb1-11", 42757, "mkcbres.txt"),
            ]
        ),
    ],
)
def test_multidimensional_knapsack(name, best, source):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    # Only mknap1-2 has a best value that isn't a whole number.
    reference = Published(best, f"{FILES}/{source}", integer=isinstance(best, int))
    assert reference.matches(model.objective_value)

    chosen = get_chosen(model)
    profit = data.profits.set_index("item")["profit"]
    assert reference.matches(profit[chosen].sum())
    used = data.usage[data.usage["item"].isin(chosen)]
    used = used.groupby("resource")["amount"].sum()
    capacity = data.capacities.set_index("resource")["capacity"]
    assert (used <= capacity + 1e-6).all()
