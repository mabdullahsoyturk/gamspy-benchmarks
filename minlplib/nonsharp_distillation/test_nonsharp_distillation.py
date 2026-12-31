import pytest

from common.reference import Published
from minlplib.nonsharp_distillation.data_loader import load
from minlplib.nonsharp_distillation.gamspy_model import STARTS, choose_starts, solve

COSTS = {"nous1": 1.567072, "nous2": 0.625967}


@pytest.mark.parametrize(("name", "reference"), COSTS.items())
def test_nonsharp_distillation(name: str, reference: float):
    data = load(name)
    model = solve(data, choose_starts(data, STARTS))
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)

    # Follow each component through the columns, and add up the cost.
    m = model.container
    feed, bypass, leave, pass_on, deliver, content, use = (
        m[symbol].toDict()
        for symbol in (
            "feed",
            "bypass",
            "leave",
            "pass_on",
            "deliver",
            "content",
            "use",
        )
    )
    columns, ends = ["column-1", "column-2"], ["top", "bottom"]
    products = list(data.products.columns)
    flows = [*feed.values(), *bypass.values(), *pass_on.values(), *deliver.values()]
    assert min(flows) >= -1e-6
    assert sum(feed.values()) + sum(bypass.values()) == pytest.approx(300)

    # The other column sends its bottom to column 2 or its top to column 1.
    source = {"column-1": ("column-2", "top"), "column-2": ("column-1", "bottom")}
    assert pass_on["column-1", "top"] == pytest.approx(0, abs=1e-6)
    assert pass_on["column-2", "bottom"] == pytest.approx(0, abs=1e-6)
    keys = {"column-1": ("A", "B"), "column-2": ("B", "C")}
    cost = 0.0
    for column in columns:
        row = data.columns.loc[column]
        enter = {
            c: feed[column] / 3 + pass_on[source[column]] * content[*source[column], c]
            for c in "ABC"
        }
        out = {
            (end, c): leave[column, end] * content[column, end, c]
            for end in ends
            for c in "ABC"
        }
        for end in ends:
            used = pass_on[column, end] + sum(deliver[column, end, p] for p in products)
            assert leave[column, end] == pytest.approx(used, abs=1e-5)
            assert sum(content[column, end, c] for c in "ABC") == pytest.approx(1)
        for c in "ABC":
            assert enter[c] == pytest.approx(out["top", c] + out["bottom", c], abs=1e-5)
        total = sum(enter.values())
        if total < 1e-6:
            continue
        assert use[column] == pytest.approx(1)
        light, heavy = keys[column]
        recoveries = (
            out["top", light] / enter[light],
            out["bottom", heavy] / enter[heavy],
        )
        assert all(0.85 - 1e-6 <= part <= 1 + 1e-6 for part in recoveries)
        cost += row["fixed_cost"] + total * (
            row["flow_cost"]
            + row["light_recovery_cost"] * recoveries[0]
            + row["heavy_recovery_cost"] * recoveries[1]
            + sum(row[f"cost_{c}"] * enter[c] / total for c in "ABC")
        )
    assert content["column-1", "top", "C"] == content["column-2", "bottom", "A"] == 0

    for p in products:
        for c in "ABC":
            made = bypass[p] / 3 + sum(
                deliver[column, end, p] * content[column, end, c]
                for column in columns
                for end in ends
            )
            assert made == pytest.approx(data.products.loc[c, p], abs=1e-4)
    assert cost == pytest.approx(model.objective_value, abs=1e-6)
