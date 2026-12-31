"""Load OR-Library constrained guillotine cutting instances."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import guillotine_cutting, instances
from common.guillotine_cutting import Cuts

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    pieces: pd.DataFrame  # piece, length, width, limit, value
    cuts: Cuts  # the plates and cuts that a solution may need


def load(name: str) -> Data:
    """Load an instance by name, such as cgcut1."""
    instance = guillotine_cutting.read(instances.locate(HERE, name))
    return Data(pieces=instance.pieces, cuts=guillotine_cutting.find_cuts(instance))


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        instance = guillotine_cutting.read(instances.locate(HERE, name))
        print(name, instance.stock, len(instance.pieces))
