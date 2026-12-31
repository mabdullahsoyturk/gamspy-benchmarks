# Packing cubes into the smallest box

Pack cubes with the sides 1, 2, …, $`n`$ into a box. Find the box with the smallest sum of length, width and height.

MIPLIB has the version with five cubes [1]. The model behind it is by J. Pape-Lange [2].

## Formulation

**Sets**

- $`I = \{1, \dots, n\}`$: cubes. Cube $`i`$ has the side $`i`$.
- $`D`$: directions: length, width and height

**Parameters**

- $`M = 1 + 2 + \dots + n`$: length of a box that has all cubes in one line (`longest` in the code)

**Variables**

- $`s_{id} \ge 0`$: where cube $`i`$ starts in direction $`d`$ (`start`)
- $`b_d \in [0, M]`$: side of the box (`box`)
- $`z_{ijd} \in \{0, 1\}`$ for $`i \ne j`$: 1 only if cube $`i`$ ends before cube $`j`$ starts in this direction (`before`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{d \in D} b_d \\
\text{s.t.} \quad & s_{id} + i \le b_d && \forall i, d \\
& s_{id} + i \le s_{jd} + M (1 - z_{ijd}) && \forall i \ne j, d \\
& \sum_{d \in D} (z_{ijd} + z_{jid}) \ge 1 && \forall i < j \\
& b_d \le b_{d-1} && \forall d > 1
\end{aligned}
```

The constraints say, in order:

1. The cubes are inside the box.
2. If $`z_{ijd} = 1`$, cube $`i`$ ends before cube $`j`$ starts.
3. Two cubes don't overlap, because one of them ends before the other one starts in some direction.
4. The box is turned so that its sides are sorted.

The model in MIPLIB splits the space into small cubes with side 1, and has two binary variables for each of them and each cube. So it is much larger. The best sum is the same: if all cubes are moved as far as possible to one corner, one direction after the other, they start at integer positions.

## Run it

```bash
uv run python miplib/cubes_in_smallest_box/gamspy_model.py      # 5 cubes
uv run python miplib/cubes_in_smallest_box/gamspy_model.py 7
```

All instances below fit the demo license.

## Results

CPLEX proved all these results.

| Cubes | Variables | Constraints | Sum of the sides | Reference value | Type |
|---|---|---|---|---|---|
| 3 | 30 | 32 | 11 | 11 | Computed |
| 5 (`neos-5149806-wieprz`) | 78 | 87 | 21 | 21 [1] | Published |
| 6 | 111 | 125 | 26 | 26 | Proven |
| 7 | 150 | 170 | 31 | 31 | Proven |

The model in MIPLIB has 33,753 variables and 65,380 constraints. For three cubes, the two largest ones need a side of at least 2 + 3, and the other two sides must be at least 3. A box with these sides is large enough.

## Source

- **Problem:** the model of J. Pape-Lange, which H. Mittelmann submitted to MIPLIB [2]. It states no license. The number of cubes is the only data, so there is no `instances.csv`.

References:

1. MIPLIB 2017, instance [`neos-5149806-wieprz`](https://miplib.zib.de/instance_details_neos-5149806-wieprz.html).
2. J. Pape-Lange, "3D Packing", model `ns5149806.zpl`. It is in the [collection of models](https://miplib.zib.de/download.html) of MIPLIB 2017.
