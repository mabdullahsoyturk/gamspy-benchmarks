# Symmetric TSP

The traveling salesman problem: given the distances between cities, find the shortest round trip that visits every city exactly once. It is symmetric because the distance from one city to another is the same in both directions.

The hard part is preventing *subtours*, which are separate round trips that each visit only some of the cities. The two formulations here differ in how they do that.

| Formulation | File | How it prevents subtours | Use it for |
|---|---|---|---|
| Miller-Tucker-Zemlin (MTZ) [1] | [gamspy_model.py](gamspy_model.py) | Numbers the cities in the order they are visited | Small instances |
| Subtour elimination [2] | [subtour_elimination.py](subtour_elimination.py) | Solves the model repeatedly, forbidding the subtours it finds | Larger instances |

How long MTZ takes depends on the instance, not only on its size: `berlin52` takes seconds, but `ulysses22` and `dantzig42` aren't proven optimal within a minute.

## MTZ formulation

**Sets**

- $`i, j \in I`$: cities, numbered $`1, \dots, n`$. The trip starts in city 1.

**Parameters**

- $`d_{ij}`$: distance from city $`i`$ to city $`j`$

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the trip goes directly from city $`i`$ to city $`j`$ (`travel` in the code)
- $`u_i \in [2, n]`$: position of city $`i \ne 1`$ in the trip (`position` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \ne j} d_{ij} x_{ij} \\
\text{s.t.} \quad & \sum_{j \ne i} x_{ij} = 1 && \forall i \in I \\
& \sum_{i \ne j} x_{ij} = 1 && \forall j \in I \\
& u_j \ge u_i + 1 - (n - 1)(1 - x_{ij}) && \forall i \ne j,\ i \ne 1,\ j \ne 1
\end{aligned}
```

If the trip goes from $`i`$ to $`j`$, the last constraint gives $`j`$ a later position than $`i`$. A subtour without city 1 would need positions that keep increasing around a circle, which is impossible.

## Subtour elimination formulation

The distances are symmetric, so one variable per pair of cities is enough. Let $`E`$ be all pairs $`i < j`$, and let $`\mathcal{S}`$ be the subtours found so far, each one a set of cities.

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the trip goes directly between cities $`i`$ and $`j`$ (`use` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i,j) \in E} d_{ij} x_{ij} \\
\text{s.t.} \quad & \sum_{j : (i,j) \in E} x_{ij} + \sum_{j : (j,i) \in E} x_{ji} = 2 && \forall i \in I \\
& \sum_{(i,j) \in E : i, j \in S} x_{ij} \le |S| - 1 && \forall S \in \mathcal{S}
\end{aligned}
```

1. Start with $`\mathcal{S}`$ empty and solve the model.
2. If the solution is a single trip, it is optimal. Every constraint added so far holds for every valid trip, so no shorter one was cut off.
3. Otherwise, add its subtours to $`\mathcal{S}`$ and solve again.

## Run it

```bash
uv run python tsplib/symmetric_tsp/gamspy_model.py              # MTZ on example
uv run python tsplib/symmetric_tsp/gamspy_model.py gr24         # 24 cities
uv run python tsplib/symmetric_tsp/subtour_elimination.py       # example
uv run python tsplib/symmetric_tsp/subtour_elimination.py a280  # needs a full license
```

The first three fit the demo license. [example](data/example.tsp) is a small instance that we made up. [instances.csv](instances.csv) lists all 111 instances of TSPLIB, which the code downloads when they are first used. The largest have tens of thousands of cities, which is far too many for these models.

## Results

Every instance below was solved to proven optimality with CPLEX, GAMSPy's default solver for this model. Subtour elimination starts with the constraints listed here and adds more in each round.

| Formulation | Instance | Cities | Variables | Constraints | Trip length | Reference value | Type |
|---|---|---|---|---|---|---|---|
| MTZ | `example` | 16 | 255 | 242 | 286 | 286 | Proven |
| MTZ | `burma14` | 14 | 195 | 184 | 3,323 | 3,323 [3] | Published |
| MTZ | `gr24` | 24 | 575 | 554 | 1,272 | 1,272 [3] | Published |
| Subtour elimination | `example` | 16 | 120 | 16 | 286 | 286 | Proven |
| Subtour elimination | `dantzig42` | 42 | 861 | 42 | 699 | 699 [3] | Published |
| Subtour elimination | `att48` | 48 | 1,128 | 48 | 10,628 | 10,628 [3] | Published |
| Subtour elimination | `gr120` | 120 | 7,140 | 120 | 6,942 | 6,942 [3] | Published |
| Subtour elimination | `a280` | 280 | 39,060 | 280 | 2,579 | 2,579 [3] | Published |

For `example`, the tests get the same length with a separate method, dynamic programming.

## Source

- **Instances:** [TSPLIB](http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/), G. Reinelt, ["TSPLIB—A Traveling Salesman Problem Library"](https://doi.org/10.1287/ijoc.3.4.376), *ORSA Journal on Computing* 3 (1991), 376–384. They are downloaded from [a copy on GitHub](https://github.com/pdrozdowski/TSPLib.Net), because the official site was unreachable in December 2026.
- **Contributors, as named in the files:** `burma14` Zaw Win, `gr24` and `gr120` Groetschel, `dantzig42` Dantzig, `att48` Padberg and Rinaldi, `a280` Ludwig.
- **License:** TSPLIB doesn't state one.
- **Not included:** `linhp318`, which is `lin318` with one connection that every trip must use, and the 12 crystallography problems, which TSPLIB provides as a generator program instead of files.

References:

1. C. E. Miller, A. W. Tucker and R. A. Zemlin, ["Integer Programming Formulation of Traveling Salesman Problems"](https://doi.org/10.1145/321043.321046), *Journal of the ACM* 7 (1960), 326–329.
2. G. Dantzig, R. Fulkerson and S. Johnson, ["Solution of a Large-Scale Traveling-Salesman Problem"](https://doi.org/10.1287/opre.2.4.393), *Journal of the Operations Research Society of America* 2 (1954), 393–410.
3. TSPLIB, [optimal solutions for symmetric TSPs](https://web.archive.org/web/20230519120155/http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/STSP.html), copy in the Internet Archive.
