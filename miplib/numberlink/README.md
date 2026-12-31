# Numberlink puzzle

A grid has some pairs of equal numbers. Connect the two cells of each pair by a path. The paths go from a cell to one of the four cells next to it, and no cell belongs to two paths. Some cells can stay empty.

This puzzle is from the MiniZinc Challenge, and MIPLIB has two instances [1, 2]. There, any solution is right. The model here finds one in which the paths are as short as possible in total.

## Formulation

**Sets**

- $`X`$, $`Y`$: columns and rows of the grid
- $`K`$: numbers. The set $`E_k`$ has the two cells with the number $`k`$ (`end`).

**Variables**

- $`u_{kxy} \in \{0, 1\}`$: 1 if the path of number $`k`$ uses the cell. It is 1 for the cells in $`E_k`$ (`use`).
- $`r_{kxy} \in \{0, 1\}`$: 1 if the path connects the cell and the one to the right (`right`)
- $`d_{kxy} \in \{0, 1\}`$: 1 if the path connects the cell and the one below (`down`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{k,x,y} (r_{kxy} + d_{kxy}) \\
\text{s.t.} \quad & \sum_{k} u_{kxy} \le 1 && \forall x, y \\
& r_{kxy} + r_{k,x-1,y} + d_{kxy} + d_{k,x,y-1} = 2 u_{kxy} - [(x, y) \in E_k] && \forall k, x, y \\
& r_{kxy} \ge u_{kxy} + u_{k,x+1,y} - 1 && \forall k,\ x < |X|,\ y \\
& d_{kxy} \ge u_{kxy} + u_{k,x,y+1} - 1 && \forall k,\ x,\ y < |Y| \\
& r_{kxy} \le u_{kxy}, \quad d_{kxy} \le u_{kxy} && \forall k, x, y \\
& r_{k,x-1,y} \le u_{kxy} && \forall k,\ x > 1,\ y \\
& d_{k,x,y-1} \le u_{kxy} && \forall k,\ x,\ y > 1
\end{aligned}
```

There are no connections to cells outside of the grid. The constraints say, in order:

1. A cell belongs to at most one path.
2. A path enters and leaves each cell that it uses. At its ends, it has only one connection. The number in the brackets is 1 for the ends and 0 for other cells.
3. If a path uses two cells next to each other, it goes directly from one to the other. Otherwise, there would be a shorter path. The fourth constraint is the same for the cell below.
4. The other constraints say that a path only connects cells that it uses. For whole numbers, this follows from the second constraint, but it helps the solver.

The objective also has another use. Without it, a solution could have circles that are not connected to a path.

## Run it

```bash
uv run python miplib/numberlink/gamspy_model.py               # small
uv run python miplib/numberlink/gamspy_model.py 2012-06-28
```

The puzzle `small` has six columns and six rows and fits the demo license. The others need a full license, and the code downloads them when they are first used.

## Results

CPLEX proved all these results.

| Instance | Columns | Rows | Numbers | Variables | Constraints | Total length | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `small` | 6 | 6 | 5 | 540 | 1,176 | 31 | 31 | Proven |
| `2012-06-28` | 8 | 8 | 8 | 1,536 | 3,392 | 56 | 56 | Proven |
| `2012-07-04` | 10 | 10 | 7 | 2,100 | 4,720 | 93 | 93 | Proven |
| `2012-06-22` | 12 | 12 | 11 | 4,752 | 10,704 | 133 | 133 | Proven |
| `2012-06-29` | 12 | 12 | 11 | 4,752 | 10,704 | 133 | 133 | Proven |
| `2012-03-15` | 12 | 15 | 16 | 8,640 | 19,476 | 164 | 164 | Proven |

For `2012-03-08`, the last instance, CPLEX found no solution in 15 minutes.

The puzzle `small` has only one solution without shortcuts, and the tests find it by trying all paths. MIPLIB calls the instances `amaze22012-06-28i` and `amaze22012-07-04i`. For both, it only has the value 0 [1], which means that there is a solution.

## Source

- **Problem and data:** the problem `amaze2` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/amaze2) [2], with an MIT license. [instances.csv](instances.csv) lists its instances. The puzzle `small` is written for this example.

References:

1. MIPLIB 2017, instances [`amaze22012-06-28i`](https://miplib.zib.de/instance_details_amaze22012-06-28i.html) and [`amaze22012-07-04i`](https://miplib.zib.de/instance_details_amaze22012-07-04i.html).
2. MiniZinc benchmarks, problem `amaze2`.
