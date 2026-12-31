"""Data of the free pizza problem: the prices and the vouchers."""

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    prices: list[int]
    # Pizzas to buy, pizzas that are free, and the number of vouchers of this type
    types: dict[tuple[int, int], int]


def load(name: str = "pizza6") -> Data:
    raw = json.loads(locate(HERE, name).read_text())
    return Data(
        prices=raw["price"],
        types=Counter(zip(raw["buy"], raw["free"], strict=True)),
    )
