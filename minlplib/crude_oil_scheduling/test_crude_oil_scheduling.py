import itertools

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.crude_oil_scheduling.data_loader import Data, load
from minlplib.crude_oil_scheduling.gamspy_model import build_models, solve


def follow_schedule(data: Data, m: gp.Container) -> float:
    """Follow the oil through the tanks, check all rules, and return the profit."""
    begin, duration = m["begin"].toDict(), m["duration"].toDict()
    volume = m["volume"].toDict()
    crudes = list(data.crudes.index)
    jobs = []
    for (slot, name), used in m["use"].toDict().items():
        if used > 0.5:
            start = begin[slot, name]
            oil = {c: volume[slot, name, c] for c in crudes}
            jobs.append((int(slot), name, start, start + duration[slot, name], oil))
        else:
            assert sum(volume[slot, name, c] for c in crudes) < 1e-6
    route = {
        name: (row["start"], row["end"]) for name, row in data.operations.iterrows()
    }

    # Times and rates of each job
    for _, name, start, end, oil in jobs:
        row, amount = data.operations.loc[name], sum(oil.values())
        assert -1e-6 <= start <= end + 1e-6 <= data.days + 2e-6
        assert row["least_rate"] * (end - start) - 1e-5 <= amount
        assert amount <= row["most_rate"] * (end - start) + 1e-5
        assert amount <= row["max_volume"] + 1e-6
        if row["start"] in data.vessels.index:
            vessel = data.vessels.loc[row["start"]]
            assert start >= vessel["arrival"] - 1e-6
            assert amount == oil[vessel["crude"]] == pytest.approx(vessel["amount"])
    for name, row in data.operations.iterrows():
        times = sum(job[1] == name for job in jobs)
        assert times >= row["least_times"]
        assert not times > row["most_times"]

    # Jobs that can't overlap
    for one, two in itertools.combinations(jobs, 2):
        (a, b), (c, d) = route[one[1]], route[two[1]]
        unloading = a in data.vessels.index and c in data.vessels.index
        same_tank = a == d or b == c or (a == c and a in data.blends.index and b != d)
        same_unit = b == d and a in data.blends.index
        if unloading or same_tank or same_unit or one[1] == two[1]:
            assert one[0] != two[0]
            assert one[3] <= two[2] + 1e-5 or two[3] <= one[2] + 1e-5
            assert (one[0] < two[0]) == (one[3] <= two[2] + 1e-5) or one[2] == one[3]
    unloaded = sorted((job[2], job[1]) for job in jobs if job[1].startswith("V"))
    assert [name[:2] for _, name in unloaded] == list(data.vessels.index)

    # Contents of the tanks, slot by slot
    tanks = {
        tank: {c: row["amount"] * (c == row["crude"]) for c in crudes}
        for tank, row in data.tanks.iterrows()
    }
    profit = 0
    working = dict.fromkeys(
        data.operations["end"][data.operations["least_rate"] > 0], 0
    )
    delivered = dict.fromkeys(data.blends.index, 0)
    for _, slot_jobs in itertools.groupby(
        sorted(jobs, key=lambda x: x[0]), lambda x: x[0]
    ):
        for _, name, start, end, oil in slot_jobs:
            a, b = route[name]
            amount = sum(oil.values())
            if a in tanks:
                content = sum(tanks[a].values())
                for c in crudes:
                    share = tanks[a][c] / content if content > 1e-9 else 0
                    assert oil[c] == pytest.approx(share * amount, abs=1e-4)
                    tanks[a][c] -= oil[c]
            if b in tanks:
                for c in crudes:
                    tanks[b][c] += oil[c]
            else:
                working[b] += end - start
                delivered[a] += amount
                profit += sum(data.crudes.loc[c, "value"] * oil[c] for c in crudes)
                for k in data.crudes.columns.drop("value"):
                    level = sum(data.crudes.loc[c, k] * oil[c] for c in crudes) / amount
                    assert level >= data.blends.loc[a, f"min_{k}"] - 1e-6
                    assert level <= data.blends.loc[a, f"max_{k}"] + 1e-6
        for tank, row in data.tanks.iterrows():
            assert (
                row["least"] - 1e-5 <= sum(tanks[tank].values()) <= row["most"] + 1e-5
            )
    assert all(hours == pytest.approx(data.days) for hours in working.values())
    assert delivered == pytest.approx(data.blends["demand"].to_dict())
    return profit


@pytest.mark.parametrize(
    ("name", "slots", "value"),
    [
        ("lee1", 5, 79.75),
        pytest.param("lee2", 5, 96.169875, marks=pytest.mark.full_license),
        pytest.param("lee2", 6, 101.1745663, marks=pytest.mark.full_license),
        pytest.param("lee4", 5, 132.5476009, marks=pytest.mark.full_license),
    ],
)
def test_crude_oil_scheduling(name: str, slots: int, value: float):
    data = load(name)
    relaxation, exact = build_models(data, slots)
    bound = solve(relaxation, exact)
    assert exact.status == gp.ModelStatus.OptimalLocal
    reference = Published(value, f"MINLPLib, crudeoil_{name}_{slots:02}")
    assert reference.matches(exact.objective_value)
    assert exact.objective_value == pytest.approx(value, rel=1e-6)
    # The bound of the linear model proves that the schedule is optimal.
    assert bound == pytest.approx(exact.objective_value, rel=2e-6)
    profit = follow_schedule(data, exact.container)
    assert profit == pytest.approx(exact.objective_value, abs=1e-5)


@pytest.mark.parametrize(
    ("name", "arrivals", "oil", "limits"),
    [
        ("lee1", [0, 4], 400, [100, 100, 0.6, 0.8]),
        ("lee2", [0, 3, 6], 550, [100, 100, 100, 0.75, 1.03, 0.58, 0.83]),
        ("lee4", [0, 5, 10], 525, [60, 60, 60, 60, 2.04, 2.3]),
    ],
)
def test_data(name: str, arrivals: list[int], oil: float, limits: list[float]):
    """Check the arrivals, all oil at the start and on ships, and the blends."""
    data = load(name)
    assert data.vessels["arrival"].to_list() == arrivals
    assert data.vessels["amount"].sum() + data.tanks["amount"].sum() == oil
    demand = data.blends["demand"].to_list()
    sums = data.blends.drop(columns="demand").sum().to_list()
    assert demand + sums == pytest.approx(limits)
