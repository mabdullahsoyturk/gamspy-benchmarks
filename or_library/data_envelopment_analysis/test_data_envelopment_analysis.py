import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from or_library.data_envelopment_analysis.data_loader import Data, load, parse
from or_library.data_envelopment_analysis.gamspy_model import build_model, evaluate

# Cook and Zhu (2007), Table 2: scores of the 50 physics departments, if the research
# income is an input or an output, depending on what is better for the department.
PUBLISHED = [
    1.0,
    1.0,
    0.837244,
    0.685697,
    1.0,
    1.0,
    1.0,
    0.811941,
    1.0,
    0.906595,
    0.890126,
    0.709313,
    0.803249,
    0.767744,
    0.704214,
    0.54274,
    0.819451,
    0.627824,
    1.0,
    1.0,
    0.699625,
    0.716738,
    0.617112,
    1.0,
    1.0,
    1.0,
    0.855471,
    1.0,
    0.824968,
    1.0,
    0.775853,
    0.896402,
    1.0,
    1.0,
    1.0,
    0.8369,
    0.830789,
    0.833414,
    0.791219,
    0.741404,
    1.0,
    0.847172,
    0.920638,
    1.0,
    1.0,
    1.0,
    0.688445,
    0.938878,
    1.0,
    0.841683,
]
# Their score for these departments is 1, but other departments prove that it's lower.
DIFFERENT = {2, 20, 26, 30, 45, 46}


def to_table(amounts: pd.DataFrame) -> pd.DataFrame:
    """Return the amounts with a row for each unit and a column for each measure."""
    return amounts.pivot(index="unit", columns="measure", values="amount")


def check(model: gp.Model, data: Data, unit: int, score: float) -> None:
    """Prove that the score is the best possible one, without the model.

    The weights prove that the unit can reach this score. The other units prove that it
    can't reach more: together, some of them make as much with less input.
    """
    m = model.container
    used, made = to_table(data.inputs), to_table(data.outputs)
    v = pd.Series(m["input_weight"].toDict()).reindex(used.columns)
    w = pd.Series(m["output_weight"].toDict()).reindex(made.columns)
    assert min(v.min(), w.min()) >= 0
    cost, worth = used @ v, made @ w
    assert (worth <= cost + 1e-5).all()
    assert worth[unit] / cost[unit] == pytest.approx(score, abs=1e-5)

    records = m["compare"].records
    share = pd.Series(records["marginal"].abs().to_numpy(), records["u"].astype(int))
    assert (share @ used <= score * used.loc[unit] + 1e-3).all()
    assert (share @ made >= made.loc[unit] - 1e-3).all()


def solve(data: Data) -> pd.Series:
    """Return the scores of all units, after checking each of them."""
    model = build_model(data)
    m = model.container
    model.freeze(modifiables=[m["own_used"], m["own_made"]])
    scores = {}
    for unit in data.inputs["unit"].unique():
        scores[unit] = evaluate(model, data, unit)
        check(model, data, unit, scores[unit])
    model.unfreeze()
    return pd.Series(scores)


def make_data(inputs: list[list[float]], outputs: list[list[float]]) -> Data:
    """Return a problem with a list of inputs and a list of outputs for each unit."""
    tables = [
        pd.DataFrame(
            [
                (unit, f"{kind} {number}", amount)
                for unit, amounts in enumerate(rows, 1)
                for number, amount in enumerate(amounts, 1)
            ],
            columns=["unit", "measure", "amount"],
        )
        for kind, rows in (("input", inputs), ("output", outputs))
    ]
    return Data(*tables)


def test_parser():
    data = load("dea2-in")
    used, made = to_table(data.inputs), to_table(data.outputs)
    assert used.shape == made.shape == (50, 3)
    # The first line of the file is 528 64 254 145 0 26, and the rating.
    columns = ["general expenditure", "equipment expenditure", "research income"]
    assert used.loc[1, columns].tolist() == [528, 64, 254]
    columns = ["undergraduates", "taught postgraduates", "research postgraduates"]
    assert made.loc[1, columns].tolist() == [145, 0, 26]

    data = load("dea2-out")
    assert to_table(data.inputs).shape == (50, 2)
    assert to_table(data.outputs).loc[1, "research income"] == 254

    data = load("dea4")
    assert to_table(data.inputs).loc[1].tolist() == [9.13]
    assert sorted(to_table(data.outputs).loc[1]) == [3.84, 7.525, 21.958, 34.114]


def test_wrong_names():
    with pytest.raises(ValueError, match="dea1-in or dea1-out"):
        load("dea1")
    data = parse("1 2\n3 4\n", ["a", "b"], ["b"], ["a"])
    assert data.inputs.to_numpy().tolist() == [[1, "b", 2], [2, "b", 4]]
    assert data.outputs.to_numpy().tolist() == [[1, "a", 1], [2, "a", 3]]


def test_one_input_and_one_output():
    # Here, the score is the output for each input, compared to the best unit.
    data = make_data([[2], [4], [5]], [[2], [8], [5]])
    assert solve(data).tolist() == pytest.approx([0.5, 1, 0.5])


def test_two_inputs():
    # All units make the same. Unit 3 needs 25% more than unit 1 and unit 2 on average.
    # The best choice of unit 4 is to ignore the second input. Then it needs 3 instead
    # of 2. A negative weight for the second input would be even better.
    data = make_data([[2, 4], [4, 2], [3.75, 3.75], [3, 8]], [[1]] * 4)
    assert solve(data).tolist() == pytest.approx([1, 1, 0.8, 2 / 3])


def test_two_outputs():
    # The same idea with outputs: unit 3 ignores the second one.
    data = make_data([[1]] * 3, [[2, 4], [4, 2], [2, 0.5]])
    assert solve(data).tolist() == pytest.approx([1, 1, 0.5])


def test_published():
    data = [load(name) for name in ("dea2-in", "dea2-out")]
    scores = pd.concat([solve(problem) for problem in data], axis=1).max(axis=1)
    for unit, value in enumerate(PUBLISHED, 1):
        if unit in DIFFERENT:
            assert scores[unit] < 0.95
        else:
            assert Published(value, "Cook and Zhu (2007)").matches(scores[unit])


@pytest.mark.parametrize("name", ["dea1-in", "dea1-out", "dea4"])
def test_other_problems(name):
    scores = solve(load(name))
    assert scores.max() == pytest.approx(1)
