import gamspy as gp
import pytest

from common.reference import Published
from minlplib.graph_partitioning.data_loader import load
from minlplib.graph_partitioning.gamspy_model import OPTIONS, build_model


@pytest.mark.parametrize(
    ("name", "parts", "reference"),
    [
        ("nemhaus", 1, 31),
        ("nemhaus", 4, 0),
        ("graphpart_2g-0044-1601", 3, -954077),
        ("graphpart_2g-1010-0824", 3, -7024864),
        ("graphpart_clique-20", 3, 147),
        ("graphpart_3g-0444-0444", 3, -7603756),
    ],
)
def test_graph_partitioning(name: str, parts: int, reference: int):
    data = load(name, parts)
    model = build_model(data)
    model.solve(options=OPTIONS)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    # The solver proves that nothing is better by 1 or more.
    assert model.objective_estimation > model.objective_value - 1
    published = Published(reference, f"MINLPLib or its source, {name}", integer=True)
    assert published.matches(model.objective_value)

    # Add up the edges inside the parts.
    chosen = model.container["chosen"].toDict()
    pairs = [key for key, value in chosen.items() if value > 0.5]
    part = {int(node): part for node, part in pairs}
    assert len(pairs) == len(part)
    assert set(part) == set(data.edges["first"]) | set(data.edges["second"])
    assert len(set(part.values())) <= parts
    inside = data.edges["first"].map(part) == data.edges["second"].map(part)
    assert data.edges["weight"][inside].sum() == reference
