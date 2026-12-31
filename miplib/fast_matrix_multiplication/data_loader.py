"""The tensor of the product of two square matrices."""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    size: int  # rows and columns of the matrices
    symmetric: int  # columns that are the same in all three factors
    triples: int  # groups of three columns that change places

    @property
    def multiplications(self) -> int:
        return self.symmetric + 3 * self.triples

    @property
    def tensor(self) -> pd.DataFrame:
        """Return the entries that are 1.

        The entry (i, j, k) says if the product of number i of the first matrix and
        number j of the second one is a part of number k of the result. The numbers of
        the result are counted by columns, and the other ones by rows. So the tensor
        stays the same if i, j and k change places in a circle.
        """
        n = range(self.size)
        return pd.DataFrame(
            [
                (row * self.size + mid, mid * self.size + col, col * self.size + row)
                for row in n
                for mid in n
                for col in n
            ],
            columns=["i", "j", "k"],
        )

    @property
    def same_column(self) -> pd.DataFrame:
        """Return which column of U is the same as a column of U, V or W.

        The columns are in the groups A, B, C and D: U = [A B C D], V = [A D B C] and
        W = [A C D B]. A has `symmetric` columns, and the others have `triples` each.
        """
        a = list(range(self.symmetric))
        b, c, d = (
            [self.symmetric + group * self.triples + t for t in range(self.triples)]
            for group in range(3)
        )
        factors = {"U": a + b + c + d, "V": a + d + b + c, "W": a + c + d + b}
        return pd.DataFrame(
            [
                (factor, column, same)
                for factor, columns in factors.items()
                for column, same in enumerate(columns)
            ],
            columns=["factor", "column", "same"],
        )


INSTANCES = {
    "fastxgemm-n2r7s4t1": Data(size=2, symmetric=4, triples=1),
    "fastxgemm-n2r6s0t2": Data(size=2, symmetric=0, triples=2),
}


def load(name: str = "fastxgemm-n2r7s4t1") -> Data:
    return INSTANCES[name]
