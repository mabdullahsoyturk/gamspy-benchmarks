import gamspy as gp

from common.reference import Published
from minlplib.launch_vehicle_design.data_loader import load
from minlplib.launch_vehicle_design.gamspy_model import build_model

SOURCE = "MINLPLib, instance launch, https://www.minlplib.org/launch.html"


def test_launch_vehicle_design():
    model = build_model(load())
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(2257.797558, SOURCE).matches(model.objective_value)
