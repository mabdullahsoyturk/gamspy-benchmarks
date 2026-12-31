# Fillomino puzzle

Write a number in each empty cell of a grid. Cells next to each other with the same number are in the same region, and each number has to be the size of its region. Some numbers are given.

This puzzle is from the MiniZinc Challenge, and MIPLIB has one instance [1, 2].

## Formulation

The code first finds all possible regions. A region is a connected set of at most nine cells. It is possible if it has no given number other than its size, and if no cell next to it has its size as a given number. Then the model chooses the regions.

**Sets**

- $`I`$: cells
- $`R`$: possible regions. The set $`I_r`$ has the cells of region $`r`$ (`has`).
- $`K`$: sizes of regions. The set $`R_k`$ has the regions with the size $`k`$ (`size`).
- $`E`$: pairs of cells next to each other (`pair`)

**Variables**

- $`x_r \in \{0, 1\}`$: 1 if the solution has this region (`choose`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{r} x_r \\
\text{s.t.} \quad & \sum_{r : i \in I_r} x_r = 1 && \forall i \\
& \sum_{r \in R_k : i \in I_r,\ j \notin I_r} x_r + \sum_{r \in R_k : j \in I_r,\ i \notin I_r} x_r \le 1 && \forall (i, j) \in E,\ k
\end{aligned}
```

The first constraint puts each cell in one region. The second one says that two regions next to each other have different sizes. Otherwise, they would be one larger region.

A puzzle for people has only one solution, but some of these have more. All solutions are right, so MIPLIB has no objective. The model here finds one with the fewest regions.

## Run it

```bash
uv run python miplib/fillomino/gamspy_model.py          # 7x7_0
uv run python miplib/fillomino/gamspy_model.py 5x5_1
```

All instances fit the demo license. The code downloads them when they are first used, except for `7x7_0`.

## Results

CPLEX proved all these results.

| Instance | Cells | Given numbers | Variables | Constraints | Regions | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `08` | 16 | 2 | 1,103 | 232 | 3 | 3 | Proven |
| `5x5_1` | 25 | 9 | 321 | 352 | 8 | 8 | Proven |
| `6x6_0` | 36 | 15 | 297 | 462 | 11 | 11 | Proven |
| `7x7_0` (`fillomino7x7-0i`) | 49 | 17 | 1,795 | 665 | 15 | 15 | Proven |

For `fillomino7x7-0i`, MIPLIB only has the value 0 [1], which means that there is a solution. This instance has 12,877 variables there, because it comes from a model for other solvers that was translated automatically.

## Source

- **Problem and data:** the problem `fillomino` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/fillomino) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all instances.

References:

1. MIPLIB 2017, instance [`fillomino7x7-0i`](https://miplib.zib.de/instance_details_fillomino7x7-0i.html).
2. MiniZinc benchmarks, problem `fillomino`.
