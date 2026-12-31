# Rectilinear Steiner

Connect all given points in the plane with a network of horizontal and vertical lines that is as short as possible. The network may use new points, called *Steiner points*, where lines meet. This problem appears in chip design, where wires often only run in these two directions.

The points are the same as in the [Euclidean Steiner problem](../euclidean_steiner/README.md), where lines can have any direction.

## Formulation

New points could be anywhere in the plane. But Hanan showed that there is always a best network on a small grid. To get it, draw a horizontal and a vertical line through each given point. Then the problem is to choose pieces of this grid that connect all given points, which is a linear model.

**Sets**

- $`i, j \in N`$: corners of the grid, where two lines meet
- $`A`$: pieces of the grid from corner $`i`$ to the next corner $`j`$, in both directions (`piece` in the code)
- $`k \in K \subset N`$: corners with a given point, but not the first one. The first one is the corner with the lowest number

**Parameters**

- $`c_{ij}`$: length of the piece from $`i`$ to $`j`$ (`length` in the code)
- $`b_{ki}`$: 1 if $`i`$ is the first given point, −1 if $`i = k`$, and 0 for all other corners (`balance` in the code)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the network has the piece from $`i`$ to $`j`$ (`use` in the code)
- $`y_{kij} \ge 0`$: 1 if the way from the first point to $`k`$ goes from $`i`$ to $`j`$ (`way` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j) \in A} c_{ij} x_{ij} \\
\text{s.t.}\quad & \sum_{j : (i,j) \in A} y_{kij} - \sum_{j : (j,i) \in A} y_{kji} = b_{ki} && k \in K,\ i \in N \\
& y_{kij} \le x_{ij} && k \in K,\ (i,j) \in A
\end{aligned}
```

- **Ways:** there is a way from the first given point to each other one. So the network connects all points.
- **Pieces:** the ways only use pieces of the network. Several ways can share a piece, but its length counts only once.

The ways are continuous variables. Even if a way is split into fractions, all of its parts only use pieces of the network. So there is also a whole way, and the length stays the same.

## Run it

```bash
uv run python or_library/rectilinear_steiner/gamspy_model.py              # estein1-9, 7 points
uv run python or_library/rectilinear_steiner/gamspy_model.py estein10-1   # 10 points
uv run python or_library/rectilinear_steiner/gamspy_model.py estein20-1   # 20 points
```

The last number in a name is the number of the problem in its file. For example, `estein1-9` is problem 9 of the file `estein1`. It fits the demo license, but the other two problems don't.

## Data

OR-Library uses the same 15 files for the Euclidean and the rectilinear problem. They have 242 problems with 3 to 10,000 points. Its optimal values are only for the Euclidean problem. For the rectilinear problem, SteinLib has optimal values for the files from `estein10` on. It multiplies all coordinates by 10,000,000, so its value for `estein10-1` is 22,920,745.

## Results

CPLEX, GAMSPy's default solver for this model, solved all problems in this table to proven optimality.

| Problem | Points | Variables | Constraints | Length | Reference value | Type |
|---|---|---|---|---|---|---|
| `estein1-9` | 7 | 308 | 354 | 1.64 | 1.64 | Proven |
| `estein10-1` | 10 | 3,600 | 4,140 | 2.2920745 | 2.2920745 [1] | Published |
| `estein10-2` | 10 | 3,600 | 4,140 | 1.9134104 | 1.9134104 [1] | Published |
| `estein20-1` | 20 | 30,400 | 36,480 | 3.3703886 | 3.3703886 [1] | Published |
| `estein30-1` | 30 | 104,400 | 127,020 | 4.0692993 | 4.0692993 [1] | Published |

`estein40-1` with 40 points has 249,600 variables and 305,760 constraints, which is too large for this model. Within a time limit of 30 minutes, CPLEX didn't even solve the linear relaxation. So it had no useful lower bound, and only a poor solution with an objective value of 150.8, which uses the whole grid, mostly in both directions. The published optimal value is 4.4841522 [1].

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/rsteininfo.html), under the [MIT license](../DATA_LICENSE). The problems in `estein1` come from J. Soukup and W. F. Chow (1973).
- **Origin:** J. E. Beasley, ["A heuristic for Euclidean and rectilinear Steiner problems"](https://doi.org/10.1016/0377-2217(92)90214-T), *European Journal of Operational Research* 58(2) (1992), 284–292.
- **Grid:** M. Hanan, ["On Steiner's problem with rectilinear distance"](https://doi.org/10.1137/0114025), *SIAM Journal on Applied Mathematics* 14(2) (1966), 255–265.
- **Formulation:** the usual model with one flow for each point.
- [1] **Reference values:** T. Koch, A. Martin and S. Voß, [SteinLib](https://steinlib.zib.de/steinlib.php), test sets [ES10FST](https://steinlib.zib.de/showset.php?ES10FST), [ES20FST](https://steinlib.zib.de/showset.php?ES20FST), [ES30FST](https://steinlib.zib.de/showset.php?ES30FST) and [ES40FST](https://steinlib.zib.de/showset.php?ES40FST).
