# Two-dimensional bin packing

Pack all rectangular items into bins, so that the total area of the used bins is as small as possible. The bins can have different sizes, and only the listed bins are available. The items can't overlap or be rotated.

If all bins have the same size, this means using as few bins as possible.

## Formulation

All items can be pushed to the left and down until they touch another item or the side of the bin. So the left and lower side of each item is at 0 or at a sum of sizes of other items, and the model only needs these positions. [data_loader.py](data_loader.py) lists them.

**Sets**

- $`b \in B`$: bins
- $`i \in I`$: items. Items of the same size are counted together.
- $`x, u \in X`$: positions along the width of a bin
- $`y, v \in Y`$: positions along the height of a bin
- $`F`$: combinations $`(b, i, x, y)`$ where item $`i`$ stays in bin $`b`$ if its lower left corner is at $`(x, y)`$ (`fits` in the code)
- $`P_b`$: positions $`(u, v)`$ in bin $`b`$ (`in_bin` in the code)
- $`O_{buv} \subseteq F`$: placements in bin $`b`$ in which the item lies over the point $`(u, v)`$. The code splits this into `covers_x` and `covers_y`.

**Parameters**

- $`W_b`$, $`H_b`$: width and height of bin $`b`$ (`bin_width` and `bin_height` in the code)
- $`w_i`$, $`h_i`$: width and height of item $`i`$
- $`n_i`$: number of items $`i`$ (`count` in the code)

**Variables**

- $`z_b \in \{0, 1\}`$: 1 if bin $`b`$ is used (`use` in the code)
- $`p_{bixy} \in \{0, 1\}`$: 1 if an item $`i`$ has its lower left corner at $`(x, y)`$ in bin $`b`$ (`place` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{b \in B} W_b H_b z_b \\
\text{s.t.} \quad & \sum_{(b,x,y) : (b,i,x,y) \in F} p_{bixy} = n_i && \forall i \in I \\
& \sum_{(b,i,x,y) \in O_{buv}} p_{bixy} \le z_b && \forall b \in B,\ (u, v) \in P_b \\
& \sum_{(i,x,y) : (b,i,x,y) \in F} w_i h_i p_{bixy} \le W_b H_b z_b && \forall b \in B \\
& z_b \in \{0, 1\} && \forall b \in B \\
& p_{bixy} \in \{0, 1\} && \forall (b,i,x,y) \in F
\end{aligned}
```

The first constraint packs all items. The second one prevents overlaps, and keeps unused bins empty. The third one says that the items in a bin can't have a larger area than the bin. It isn't needed for a correct solution, but it helps the solver.

## Run it

```bash
uv run python or_library/two_dimensional_bin_packing/gamspy_model.py                      # binpacktwo-ngcut1
uv run python or_library/two_dimensional_bin_packing/gamspy_model.py binpacktwo-ngcut9    # needs a full license
```

The first one fits the demo license.

The spreadsheet `binpacktwo` contains 43 problems:

- `cgcut1` to `cgcut3`, `gcut1` to `gcut13` and `ngcut1` to `ngcut12` are cutting problems from the literature, changed into bin packing problems. Each one has a single size of bin. The spreadsheet also lists 10 to 20 bins for each problem, but the 20 bins for `cgcut3` aren't enough: 21 of its items are so large that no two of them fit in the same bin. So the model doesn't use this number. Instead, [data_loader.py](data_loader.py) lists as many bins as a simple packing in rows needs.
- `M1a` to `M3e` are the problems of Hopper and Turton. They have 100 or 150 items and up to 20 bins of six sizes. They are too large for this model: for `M1a`, it has about 156,000 variables.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality.

| Problem | Bin | Items | Variables | Constraints | Bins used | Total area | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `binpacktwo-ngcut1` | 10 × 10 | 10 | 183 | 197 | 3 | 300 | 300 | Proven |
| `binpacktwo-ngcut2` | 10 × 10 | 17 | 1,004 | 411 | 4 | 400 | 400 | Proven |
| `binpacktwo-ngcut3` | 10 × 10 | 21 | 1,392 | 374 | 3 | 300 | 300 | Proven |
| `binpacktwo-ngcut4` | 15 × 10 | 7 | 138 | 107 | 2 | 300 | 300 | Proven |
| `binpacktwo-ngcut5` | 15 × 10 | 14 | 440 | 331 | 3 | 450 | 450 | Proven |
| `binpacktwo-ngcut6` | 15 × 10 | 15 | 1,659 | 433 | 3 | 450 | 450 | Proven |
| `binpacktwo-ngcut7` | 20 × 20 | 8 | 572 | 286 | 1 | 400 | 400 | Proven |
| `binpacktwo-ngcut8` | 20 × 20 | 13 | 688 | 409 | 2 | 800 | 800 | Proven |
| `binpacktwo-ngcut9` | 20 × 20 | 18 | 4,808 | 1,382 | 3 | 1,200 | 1,200 | Proven |
| `binpacktwo-ngcut10` | 30 × 30 | 13 | 642 | 575 | 3 | 2,700 | 2,700 | Proven |
| `binpacktwo-ngcut11` | 30 × 30 | 15 | 2,907 | 1,690 | 2 | 1,800 | 1,800 | Proven |
| `binpacktwo-cgcut1` | 15 × 10 | 16 | 1,413 | 370 | 2 | 300 | 300 | Proven |
| `binpacktwo-gcut1` | 250 × 250 | 10 | 1,810 | 3,925 | 5 | 312,500 | 312,500 | Proven |

OR-Library doesn't list optimal values for these problems.

## Source

- **Instances:** [OR-Library, two-dimensional bin packing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/binpacktwoinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin of `M1a` to `M3e`:** E. Hopper and B. C. H. Turton, "An Empirical Study of Meta-Heuristics Applied to 2D Rectangular Bin Packing", *Studia Informatica* 2 (2002).
- **Origin of the other problems:** S. Martello and D. Vigo, ["Exact Solution of the Two-Dimensional Finite Bin Packing Problem"](https://doi.org/10.1287/mnsc.44.3.388), *Management Science* 44 (1998), 388–399. They changed cutting problems of Christofides and Whitlock and of Beasley into bin packing problems.
- **Formulation:** written for this repo. It places items on a list of positions, like the model for [constrained non-guillotine cutting](../constrained_non_guillotine_cutting/README.md).
