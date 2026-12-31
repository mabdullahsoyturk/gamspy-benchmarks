import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from minlplib.social_accounting_matrix.data_loader import load
from minlplib.social_accounting_matrix.gamspy_model import build_model

REFERENCE = Published(0.50796042, "MINLPLib, cesam2cent")


def test_social_accounting_matrix():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    assert REFERENCE.matches(model.objective_value)

    # Each account gets as much as it pays.
    flow = pd.Series(model.container["flow"].toDict()).unstack().fillna(0)
    assert flow.sum().to_dict() == pytest.approx(flow.sum(axis=1).to_dict())
