from collections import Counter

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.free_pizza.data_loader import Data, load
from miplib.free_pizza.gamspy_model import build_model, get_vouchers, solve

# Paid pizzas that no voucher needed yet, free places, and used vouchers of each type.
State = tuple[int, int, tuple[int, ...]]


def compute_price(data: Data) -> int:
    """Go through the pizzas from the most expensive one, and keep all states."""

    def use_vouchers(prices: dict[State, int]) -> dict[State, int]:
        todo = list(prices.items())
        while todo:
            (paid, free, used), price = todo.pop()
            for v, ((buy, get), number) in enumerate(data.types.items()):
                if used[v] < number and buy <= paid:
                    more = (*used[:v], used[v] + 1, *used[v + 1 :])
                    state = (paid - buy, free + get, more)
                    if price < prices.get(state, price + 1):
                        prices[state] = price
                        todo.append((state, price))
        return prices

    prices = use_vouchers({(0, 0, (0,) * len(data.types)): 0})
    for pizza in sorted(data.prices, reverse=True):
        new: dict[State, int] = {}
        for (paid, free, used), price in prices.items():
            choices = [((paid + 1, free, used), price + pizza)]
            if free:
                choices.append(((paid, free - 1, used), price))
            for state, total in choices:
                new[state] = min(total, new.get(state, total))
        prices = use_vouchers(new)
    return min(prices.values())


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)

    left, saved = Counter(data.prices), 0
    vouchers = get_vouchers(model, data)
    number = Counter()
    for paid, free in vouchers:
        # The voucher has the right number of pizzas, and the free ones are not more
        # expensive.
        types = [(buy, get) for buy, get in data.types if len(paid) == buy]
        assert any(len(free) <= get for _, get in types)
        assert not free or not paid or max(free) <= min(paid)
        number[len(paid)] += 1
        left.subtract([*paid, *free])
        saved += sum(free)
    assert min(left.values()) >= 0
    for buy, count in number.items():
        assert count <= sum(n for (need, _), n in data.types.items() if need == buy)
    assert sum(data.prices) - saved == reference.value


def test_default_instance():
    data = load()
    assert compute_price(data) == 210
    check(data, Proven(210, "all states", integer=True))


@pytest.mark.download
@pytest.mark.parametrize(("name", "price"), [("pizza27", 701882), ("pizza78", 564039)])
def test_published_values(name: str, price: int):
    data = load(name)
    assert compute_price(data) == price
    check(data, Published(price, f"MIPLIB 2017, {name}i", integer=True))


@pytest.mark.parametrize(
    ("prices", "types"),
    [
        ([9, 8, 7, 6, 5, 4, 3], {(1, 1): 2, (2, 3): 1}),
        ([9, 8, 7, 6, 5, 4, 3], {(3, 2): 2, (2, 1): 1}),
        ([10, 10, 9, 2, 2, 1], {(3, 3): 1, (1, 1): 1}),
        ([5, 5, 5, 5, 5], {(1, 1): 3, (4, 0): 1}),
        ([7, 6, 5], {(0, 1): 1, (5, 9): 2}),
    ],
)
def test_small_orders(prices: list[int], types: dict[tuple[int, int], int]):
    data = Data(prices=prices, types=types)
    check(data, Proven(compute_price(data), "all states", integer=True))
