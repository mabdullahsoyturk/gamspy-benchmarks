# Squaring the square

Cut a square with side $`n`$ into the fewest smaller squares. All sides are integers. With $`n = 13`$, this is an old puzzle, in which a patchwork quilt of 169 pieces is divided into square portions [2].

## Formulation

**Sets**

- $`R, C`$: rows and columns of the cells in the large square, from 1 to $`n`$
- $`S`$: sides of a small square, from 1 to $`n - 1`$
- $`F \subseteq S \times R \times C`$: sides and first cells of the small squares that are inside the large one (`fits` in the code)
- $`F_{pq} \subseteq F`$: small squares that have the cell in row $`p`$ and column $`q`$. These have $`r \le p < r + s`$ and $`c \le q < c + s`$.

**Variables**

- $`x_{src} \in \{0, 1\}`$: 1 if there is a small square with side $`s`$ and its first cell in row $`r`$ and column $`c`$ (`cut`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(s,r,c) \in F} x_{src} \\
\text{s.t.} \quad & \sum_{(s,r,c) \in F_{pq}} x_{src} = 1 && \forall p \in R, q \in C
\end{aligned}
```

The constraint says that each cell is in exactly one small square. This is the model of Kurz [2].

## Run it

```bash
uv run python miplib/squaring_the_square/gamspy_model.py       # side 13
uv run python miplib/squaring_the_square/gamspy_model.py 23
```

A large square with a side up to 17 fits the demo license. The larger ones need a full license.

## Results

CPLEX proved that these solutions are optimal.

| Side | Variables | Constraints | Squares | Reference value | Type |
|---|---|---|---|---|---|
| 13 | 818 | 169 | 11 | 11 [2] | Published |
| 17 | 1,784 | 289 | 12 | 12 [2] | Published |
| 23 | 4,323 | 529 | 13 | 13 [1] | Published |
| 31 | 10,415 | 961 | 15 | 15 [1] | Published |

If a number divides $`n`$, its solution can be made larger. So the sides that are prime numbers are the interesting ones: an even side needs only four squares.

## Source

- **Problem:** Kurz [2]. The side is the only data. So there is no `instances.csv`.

References:

1. MIPLIB 2017, instances [`square23`](https://miplib.zib.de/instance_details_square23.html) and [`square31`](https://miplib.zib.de/instance_details_square31.html).
2. S. Kurz, ["Squaring the square with integer linear programming"](https://arxiv.org/abs/1401.6387), 2014.
