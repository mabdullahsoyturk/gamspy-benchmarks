"""Data of the linear program synthesis problem: the coefficients of the function.

The files also have test values for the inputs and a limit for the number of lines. They
aren't needed here, because the model compares the coefficients themselves.
"""

import json
from pathlib import Path

from common.instances import locate

HERE = Path(__file__).parent


def load(name: str = "l2p1") -> list[int]:
    return json.loads(locate(HERE, name).read_text())["coef"]
