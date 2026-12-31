import gamspy as gp
import pytest

from common.reference import Published
from minlplib.optimal_economic_growth.data_loader import load
from minlplib.optimal_economic_growth.gamspy_model import build_model

SOURCE = "MINLPLib, instance {0}, https://www.minlplib.org/{0}.html"


# MINLPLib minimizes the negative of the objective.
@pytest.mark.parametrize(
    ("name", "value"), [("ramsey", 2.487468639), ("chakra", 179.1335579)]
)
def test_optimal_economic_growth(name, value):
    model = build_model(load(name))
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(value, SOURCE.format(name)).matches(model.objective_value)


def test_unknown_instance():
    with pytest.raises(ValueError, match="ramsey, chakra"):
        load("solow")
