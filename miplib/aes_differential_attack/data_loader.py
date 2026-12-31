"""Instances of the first step of a differential attack on AES.

An instance has only three numbers: the number of rounds, the length of the key in
bits, and the number of active bytes that the pattern must have.
"""

import json
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    rounds: int
    key_bits: int  # 128 or 192
    target: int  # active bytes of the pattern

    @property
    def key_columns(self) -> int:
        """Columns of 4 bytes in the key."""
        return self.key_bits // 32


def load(name: str = "kb128_n5_obj16") -> Data:
    values = json.loads((HERE / "data" / f"{name}.json").read_text())
    return Data(values["n"], values["KEY_BITS"], values["objective"])
