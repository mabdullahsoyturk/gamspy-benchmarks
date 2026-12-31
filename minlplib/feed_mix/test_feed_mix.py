from statistics import NormalDist

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.feed_mix.data_loader import load
from minlplib.feed_mix.gamspy_model import build_model

SOURCE = "MINLPLib, instance chance, https://www.minlplib.org/chance.html"


def test_feed_mix():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(29.89437816, SOURCE).matches(model.objective_value)

    # Extra protein costs money, so the mix has enough of it with exactly 95%.
    share = model.container["share"].records.set_index("f")["level"].astype(float)
    mean = data.mean.loc["protein"] @ share
    deviation = (data.variance.loc["protein"] @ share**2) ** 0.5
    probability = 1 - NormalDist(mean, deviation).cdf(data.requirement["protein"])
    assert probability == pytest.approx(0.95, abs=1e-4)
