"""Read OR-Library portfolio problems into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    assets: pd.DataFrame  # asset, mean return, deviation of the return
    correlations: pd.DataFrame  # first, second, correlation: in both orders
    target: float  # mean return that the portfolio must have
    count: int  # number of assets in the portfolio
    least: float  # smallest share of an asset in the portfolio


def load(name: str) -> Data:
    """Load a problem by file and point of the frontier, such as port1-1000.

    A second number is the number of assets, such as port1-1000-10. Then each of them
    has a share of at least 1%. Without it, the portfolio can have any assets.
    """
    file, *numbers = name.split("-")
    if len(numbers) not in (1, 2) or not all(n.isdigit() for n in numbers):
        raise ValueError(f"{name} isn't a name like port1-1000 or port1-1000-10")
    assets, correlations = parse(instances.locate(HERE, file).read_text())
    frontier = load_frontier(file)
    point, count = int(numbers[0]), int(numbers[-1])
    if not 1 <= point <= len(frontier):
        raise ValueError(f"The frontier of {file} has the points 1 to {len(frontier)}")
    if len(numbers) == 1:
        count, least = len(assets), 0.0
    elif 1 <= count <= len(assets):
        least = 0.01
    else:
        raise ValueError(f"{file} has {len(assets)} assets")
    target = frontier["mean"][point - 1]
    return Data(assets, correlations, target, count, least)


def load_frontier(file: str) -> pd.DataFrame:
    """Return the best mean returns and variances, for any number of assets."""
    text = instances.locate(HERE, file.replace("port", "portef")).read_text()
    numbers = [float(word) for word in text.split()]
    return pd.DataFrame({"mean": numbers[::2], "variance": numbers[1::2]})


def parse(text: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the assets and the correlations between them."""
    count, *words = text.split()
    size = int(count)
    if len(words) != 2 * size + 3 * size * (size + 1) // 2:
        raise ValueError("The file doesn't match its number of assets")
    assets = pd.DataFrame(
        {
            "asset": range(1, size + 1),
            "mean": [float(word) for word in words[: 2 * size : 2]],
            "deviation": [float(word) for word in words[1 : 2 * size : 2]],
        }
    )
    words = words[2 * size :]
    pairs = [
        (int(first), int(second), float(correlation))
        for first, second, correlation in zip(
            words[::3], words[1::3], words[2::3], strict=True
        )
    ]
    # The file has each pair once, but the model needs both orders.
    pairs += [
        (second, first, value) for first, second, value in pairs if first != second
    ]
    return assets, pd.DataFrame(pairs, columns=["first", "second", "correlation"])


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        if name.startswith("portef"):
            print(name, len(load_frontier(name.replace("portef", "port"))))
        else:
            print(name, len(parse(instances.locate(HERE, name).read_text())[0]))
