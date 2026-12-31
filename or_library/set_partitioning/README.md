# Set partitioning

A set of rows must each be covered exactly once. Each column covers some of the rows and has a cost. Choose the cheapest columns that cover every row exactly once.

Airlines use this model to schedule crews, and most of the instances come from there. A row is a flight, a column is a series of flights that one crew can work, and every flight needs exactly one crew.

The only difference from [set covering](../set_covering/README.md) is "exactly once" instead of "at least once". That makes the problem harder to satisfy: any choice of columns that is allowed here is also allowed in set covering, but not the other way around.

## Formulation

**Sets**

- $`i \in I`$: rows
- $`j \in J`$: columns
- $`J_i \subseteq J`$: columns that cover row $`i`$ (`covers` in the code)

**Parameters**

- $`c_j`$: cost of column $`j`$

**Variables**

- $`x_j \in \{0, 1\}`$: 1 if column $`j`$ is chosen (`choose` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{j \in J} c_j x_j \\
\text{s.t.} \quad & \sum_{j \in J_i} x_j = 1 && \forall i \in I
\end{aligned}
```

## Run it

```bash
uv run python or_library/set_partitioning/gamspy_model.py            # sppnw41
uv run python or_library/set_partitioning/gamspy_model.py sppnw32
```

Both fit the demo license. The other instances in the tables below have 1,000 columns or more, and most of them need a full license.

[instances.csv](instances.csv) lists 75 instances: the 60 set partitioning files, and 15 set covering files that are used for the LP relaxation below. The largest, `sppus01`, has over a million columns.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality.

| Instance | Rows | Columns | Objective | Reference value | Type |
|---|---|---|---|---|---|
| `sppnw41` | 17 | 197 | 11,307 | 11,307 [3] | Published |
| `sppnw04` | 36 | 87,482 | 16,862 | 16,862 [1] | Published |
| `sppaa04` | 426 | 7,195 | 26,374 | 26,374 [1] | Published |

OR-Library doesn't list optimal values for set partitioning, so these come from elsewhere. `sppnw04` and `sppaa04` are also in MIPLIB, as `nw04` and `air05`.

### LP relaxation

Here columns can be chosen fractionally: `build_model(data, relax=True)`. OR-Library publishes these values for set covering files whose rows must be covered exactly once.

| Instance | Rows | Columns | Objective | Reference value | Type |
|---|---|---|---|---|---|
| `scp51` | 200 | 2,000 | 365.77113 | 365.77113 [2] | Published |
| `scp52` | 200 | 2,000 | 441.68704 | 441.68704 [2] | Published |
| `scp53` | 200 | 2,000 | 376.25957 | 376.25957 [2] | Published |
| `scp54` | 200 | 2,000 | 361.00461 | 361.00461 [2] | Published |
| `scp55` | 200 | 2,000 | 384.25652 | 384.25652 [2] | Published |
| `scp56` | 200 | 2,000 | 360.66296 | 360.66296 [2] | Published |
| `scp57` | 200 | 2,000 | 436.67970 | 436.67970 [2] | Published |
| `scp58` | 200 | 2,000 | 416.13237 | 416.13237 [2] | Published |
| `scp59` | 200 | 2,000 | 432.37168 | 432.37168 [2] | Published |
| `scp510` | 200 | 2,000 | 448.11734 | 448.11734 [2] | Published |
| `scp61` | 200 | 1,000 | 298.63603 | 298.63603 [2] | Published |
| `scp62` | 200 | 1,000 | 313.91211 | 313.91211 [2] | Published |
| `scp63` | 200 | 1,000 | 315.26256 | 315.26256 [2] | Published |
| `scp64` | 200 | 1,000 | 302.47962 | 302.47962 [2] | Published |
| `scp65` | 200 | 1,000 | 337.73575 | 337.73575 [2] | Published |

## Source

- **Instances:** [OR-Library, set partitioning](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/sppinfo.html), under the [MIT license](../DATA_LICENSE).
- **`sppnw04`, `sppnw41` and `sppaa04`:** contributed to OR-Library by K. L. Hoffman and D. Levine. A subset of these files is solved in K. L. Hoffman and M. Padberg, ["Solving Airline Crew Scheduling Problems by Branch-and-Cut"](https://doi.org/10.1287/mnsc.39.6.657), *Management Science* 39 (1993), 657–682.
- **`scp51` to `scp510` and `scp61` to `scp65`:** see [set covering](../set_covering/README.md#source).

Reference values:

1. MIPLIB 2017, [`nw04`](https://miplib.zib.de/instance_details_nw04.html) and [`air05`](https://miplib.zib.de/instance_details_air05.html).
2. OR-Library, [`lpopt.txt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/lpopt.txt), values marked "lspp".
3. D. Levine, ["A Parallel Genetic Algorithm for the Set Partitioning Problem"](https://www.osti.gov/biblio/10161119), Argonne National Laboratory, ANL-94/23 (1994), Table 2.1.
