import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.space_truss_design.data_loader import AXES, load
from minlplib.space_truss_design.gamspy_model import OPTIONS, build_model


def test_space_truss_design():
    data = load()
    model = build_model(data)
    model.solve(options=OPTIONS)
    assert model.status == gp.ModelStatus.Integer
    assert Published(484.3286, "MINLPLib, space25").matches(model.objective_value)

    m = model.container
    size = m["size"].toDict()
    assert all(min(abs(area - s) for s in data.sizes) < 1e-6 for area in size.values())
    bars = data.bars.assign(area=data.bars["group"].map(size))
    weight = data.density * (bars["length"] * bars["area"]).sum()
    assert weight == pytest.approx(model.objective_value, abs=1e-6)

    # Work out how the truss moves under the load, with the stiffness of all bars.
    joints = list(data.force.index)
    stiffness = np.zeros((18, 18))
    vectors = []
    for bar in bars.itertuples():
        unit = np.array([bar.x, bar.y, bar.z]) / bar.length
        vector = np.zeros(18)
        for end, sign in ((bars.loc[bar.Index, "from"], -1), (bar.to, 1)):
            if end != "ground":
                first = 3 * joints.index(end)
                vector[first : first + 3] = sign * unit
        vectors.append(vector)
        stiffness += data.stiffness * bar.area / bar.length * np.outer(vector, vector)
    moves = np.linalg.solve(stiffness, data.force[AXES].to_numpy().ravel())
    shift = m["shift"].toDict()
    for number, move in enumerate(moves):
        joint, axis = joints[number // 3], AXES[number % 3]
        assert shift[joint, axis] == pytest.approx(move, abs=1e-5)
        if joint in ("1", "2") and axis != "z":
            assert abs(move) <= 0.35 + 1e-6
    stress = data.stiffness * np.array(vectors) @ moves / bars["length"].to_numpy()
    assert abs(stress).max() <= data.most_stress + 1e-4
