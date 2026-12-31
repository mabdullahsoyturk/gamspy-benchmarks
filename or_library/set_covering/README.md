# Set covering

Choose the cheapest set of columns so that every row is covered by at least one of them. For example, the rows can be train services and the columns possible crew shifts: every service needs a crew, and each shift has a cost.

## Formulation

**Sets**

- $`i \in I`$: rows
- $`j \in J`$: columns
- $`J_i \subseteq J`$: columns that cover row $`i`$

**Parameters**

- $`c_j`$: cost of column $`j`$

**Variables**

- $`x_j \in \{0, 1\}`$: 1 if column $`j`$ is chosen

**Model**

```math
\begin{aligned}
\min \quad & \sum_{j \in J} c_j x_j \\
\text{s.t.} \quad & \sum_{j \in J_i} x_j \ge 1 && \forall i \in I \\
& x_j \in \{0, 1\} && \forall j \in J
\end{aligned}
```

In the code, $`x_j`$ is `choose[j]` and $`J_i`$ is the set `covers[i, j]`.

## Run it

```bash
uv run python or_library/set_covering/gamspy_model.py          # scp41, fits the demo license
uv run python or_library/set_covering/gamspy_model.py scpnre1  # needs a full license
```

[instances.csv](instances.csv) lists all 87 instances.

## Results

Every instance below was solved to proven optimality with CPLEX, GAMSPy's default solver for this model.

| Instance | Rows | Columns | Objective | Reference value | Type |
|---|---|---|---|---|---|
| `scp41` | 200 | 1,000 | 429 | 429 [1] | Published |
| `scpnre1` | 500 | 5,000 | 29 | 29 [1] | Published |

### LP relaxation

Here columns can be chosen fractionally: `build_model(data, relax=True)`.

| Instance | Rows | Columns | Objective | Reference value | Type |
|---|---|---|---|---|---|
| `scp51` | 200 | 2,000 | 251.225 | 251.225 [2] | Published |
| `scp52` | 200 | 2,000 | 299.76111 | 299.76111 [2] | Published |
| `scp53` | 200 | 2,000 | 226 | 226, see below | Proven |
| `scp54` | 200 | 2,000 | 240.5 | 240.5 [2] | Published |
| `scp55` | 200 | 2,000 | 211 | 211 [2] | Published |
| `scp56` | 200 | 2,000 | 212.5 | 212.5 [2] | Published |
| `scp57` | 200 | 2,000 | 291.77778 | 291.77778 [2] | Published |
| `scp58` | 200 | 2,000 | 287 | 287, see below | Proven |
| `scp59` | 200 | 2,000 | 279 | 279 [2] | Published |
| `scp510` | 200 | 2,000 | 265 | 265, see below | Proven |
| `scp61` | 200 | 1,000 | 133.13960 | 133.13960 [2] | Published |
| `scp62` | 200 | 1,000 | 140.45652 | 140.45652 [2] | Published |
| `scp63` | 200 | 1,000 | 140.13402 | 140.13402 [2] | Published |
| `scp64` | 200 | 1,000 | 129 | 129 [2] | Published |
| `scp65` | 200 | 1,000 | 153.35287 | 153.35287 [2] | Published |

Three published LP values [2] are wrong, so our own proven values are used instead. A second solver, HiGHS, gives the same values. The published ones are higher than the best integer solutions [1], which is impossible because relaxing a minimization problem can't raise its optimum.

| Instance | Published LP value [2] | Our LP value | Best integer solution [1] |
|---|---|---|---|
| `scp53` | 233 | 226 | 226 |
| `scp58` | 289 | 287 | 288 |
| `scp510` | 288 | 265 | 265 |

## Source

- **Instances:** [OR-Library, set covering](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html), under the [MIT license](../DATA_LICENSE).
- **`scp41`, `scp51` to `scp510` and `scp61` to `scp65`:** E. Balas and A. Ho, ["Set covering algorithms using cutting planes, heuristics, and subgradient optimization: A computational study"](https://doi.org/10.1007/bfb0120886), *Mathematical Programming Studies* (1980), 37–60. OR-Library took them from J. E. Beasley, "An algorithm for set covering problems", *European Journal of Operational Research* 31 (1987), 85–93.
- **`scpnre1`:** J. E. Beasley, "A Lagrangian heuristic for set-covering problems", *Naval Research Logistics* 37 (1990), 151–164.

Reference values:

1. J. E. Beasley, ["A heuristic for the non-unicost set covering problem using local branching"](https://arxiv.org/abs/2207.03248v4) (2023). Table 2 lists the values, and the text on Table 3 says that CPLEX proved all the values used here optimal.
2. OR-Library, [`lpopt.txt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/lpopt.txt), values marked "lscp".
