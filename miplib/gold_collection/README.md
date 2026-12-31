# Collecting the most gold within a fuel limit

A plumber finds gold in the houses of a neighborhood. The route starts at one house and ends at another one, and the car has a limited amount of fuel. The plumber doesn't have to visit all houses. Find the route that collects the most gold.

This is also known as the orienteering problem. This version is from the MiniZinc Challenge, and MIPLIB has one instance [1, 2].

## Formulation

**Sets**

- $`N`$: houses. The route starts at house $`s`$ and ends at house $`e`$.
- $`A`$: roads $`(i, j)`$ that a route can use, with $`i \ne j`$, $`i \ne e`$ and $`j \ne s`$ (`arc`)
- $`C`$: circles that earlier solves found. The set $`N_c`$ has the houses of circle $`c`$ (`inside`).

**Parameters**

- $`f_{ij}`$: fuel from house $`i`$ to house $`j`$ (`fuel`). It can be different in the other direction.
- $`g_i`$: gold in the house (`gold`)
- $`F`$: fuel in the tank (`tank`)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the route has this road (`drive`)

**Model**

```math
\begin{aligned}
\max \quad & g_s + \sum_{(i,j) \in A} g_j x_{ij} - \frac{1}{F + 1} \sum_{(i,j) \in A} f_{ij} x_{ij} \\
\text{s.t.} \quad & \sum_{j : (s,j) \in A} x_{sj} = 1 \\
& \sum_{i : (i,j) \in A} x_{ij} \le 1 && \forall j \\
& \sum_{j : (j,i) \in A} x_{ji} = \sum_{j : (i,j) \in A} x_{ij} && \forall i \notin \{s, e\} \\
& \sum_{(i,j) \in A} f_{ij} x_{ij} \le F \\
& x_{ij} + x_{ji} \le 1 && \forall i < j : (i,j), (j,i) \in A \\
& \sum_{\substack{(i,j) \in A \\ i \in N_c,\ j \notin N_c}} x_{ij} \ge \sum_{j : (h,j) \in A} x_{hj} && \forall c \in C,\ h \in N_c
\end{aligned}
```

The second part of the objective is always smaller than one piece of gold. So the best route has the most gold, and among these routes it burns the least fuel. The constraints say, in order:

1. The route leaves the first house.
2. It enters each house at most once.
3. It leaves each house that it enters.
4. There is enough fuel.
5. The route doesn't go back to the house from which it came.
6. If the route visits a house of a circle, it also leaves the circle.

Without the last constraint, a solution can have circles of three or more houses that are not connected to the route. The code solves the model, adds this constraint for each circle that it finds, and solves again until there is none.

## Run it

```bash
uv run python miplib/gold_collection/gamspy_model.py                  # mario_n_medium_4
uv run python miplib/gold_collection/gamspy_model.py mario_t_hard_5
```

The instances with 15 or 30 houses fit the demo license. The ones with 100 houses need a full license. The code downloads all instances when they are first used, except for `mario_n_medium_4`.

## Results

CPLEX proved all these results. The number of constraints is the one of the last solve.

| Instance | Houses | Variables | Constraints | Gold | Gold in all houses | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `mario_easy_2` | 15 | 183 | 114 | 628 | 628 | 628 | Proven |
| `mario_n_medium_5` | 30 | 813 | 450 | 771 | 1,045 | 771 | Proven |
| `mario_n_medium_4` | 30 | 813 | 437 | 832 | 1,237 | 832 | Proven |
| `mario_t_hard_1` | 100 | 9,703 | 4,973 | 4,783 | 4,783 | 4,783 | Proven |
| `mario_t_hard_2` | 100 | 9,703 | 4,955 | 4,850 | 4,850 | 4,850 | Proven |
| `mario_t_hard_5` (`mario-t-hard5i`) | 100 | 9,703 | 4,966 | 4,482 | 4,482 | 4,482 [1] | Published |

If the route collects the gold of all houses, the fuel is not a limit.

MIPLIB writes the value as a negative number, because it only minimizes. The instance has 73,475 variables there, because it comes from a model for other solvers that was translated automatically.

## Source

- **Problem and data:** the problem `mario` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/mario) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all instances.

References:

1. MIPLIB 2017, instance [`mario-t-hard5i`](https://miplib.zib.de/instance_details_mario-t-hard5i.html).
2. A. Ollagnier and J.-G. Fages, model `mario`. It is in the MiniZinc benchmarks.
