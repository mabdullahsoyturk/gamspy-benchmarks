# Sequential ordering

Find the cheapest path that starts at the first node, visits every node exactly once and ends at the last node. Some nodes must be visited before others. For example, the nodes can be jobs on a machine: the cost is the time to change the tools between two jobs, and some jobs need the result of another one.

It's like the [asymmetric TSP](../asymmetric_tsp/README.md) with a path instead of a round trip, and with rules for the order.

## Formulation

**Sets**

- $`i, j, k \in I`$: nodes, from the first node $`a`$ to the last node $`z`$
- $`(i, j) \in P`$: node $`i`$ must be visited before node $`j`$ (`fixed` in the code)
- $`(i, j) \in S`$: steps that can be a part of the path (`steps` in the code)

**Parameters**

- $`c_{ij}`$: cost of a step (`cost` in the code)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the path goes directly from node $`i`$ to node $`j`$ (`go` in the code)
- $`y_{ij} \in \{0, 1\}`$: 1 if node $`i`$ is visited before node $`j`$, directly or not (`before` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i, j) \in S} c_{ij} x_{ij} \\
\text{s.t.} \quad & \sum_{j : (i, j) \in S} x_{ij} = 1 && \forall i \in I \setminus \{z\} \\
& \sum_{i : (i, j) \in S} x_{ij} = 1 && \forall j \in I \setminus \{a\} \\
& y_{ij} + y_{ji} = 1 && \forall i < j \\
& x_{ij} \le y_{ij} && \forall (i, j) \in S \\
& y_{ij} + x_{ji} + y_{jk} + y_{ki} \le 2 && \forall i \ne j \ne k \ne i \\
& y_{ij} = 1, \; y_{ji} = 0 && \forall (i, j) \in P
\end{aligned}
```

- **Order:** without $`x_{ji}`$, the fifth constraint says that three nodes can't each be before the next one in a circle. So $`y`$ is a real order of all nodes, and the path can't have separate round trips.
- **Stronger constraint:** the model would also be right without $`x_{ji}`$, but with it, the solver gets a better lower bound. It can be added because if the path goes directly from $`j`$ to $`i`$, no node $`k`$ is between them. Then $`y_{ij} = 0`$, and $`y_{jk}`$ and $`y_{ki}`$ can't both be 1.

**Fewer variables:** the loader first finds the rules that follow from others. If $`i`$ is before $`k`$, and $`k`$ is before $`j`$, then $`i`$ is before $`j`$. A step from $`i`$ to $`j`$ is left out of $`S`$ if $`j`$ must be before $`i`$, or if another node must be between them. The code also leaves out constraints that always hold because of $`P`$.

## Run it

```bash
uv run python tsplib/sequential_ordering/gamspy_model.py           # example, 12 nodes
uv run python tsplib/sequential_ordering/gamspy_model.py ESC12     # 14 nodes
uv run python tsplib/sequential_ordering/gamspy_model.py ESC25     # 27 nodes, needs a full license
```

`example`, `ESC07`, `ESC11` and `ESC12` fit the demo license. [example](data/example.sop) is a small instance that we made up. The number in the names of TSPLIB doesn't count the first and the last node. [instances.csv](instances.csv) lists all 41 instances of TSPLIB, which the code downloads when they are first used.

## Results

The variables include the ones with a fixed value.

| Instance | Nodes | Variables | Constraints | Path cost | Reference value | Type |
|---|---|---|---|---|---|---|
| `example` | 12 | 221 | 889 | 277 | 277 | Proven |
| `ESC07` | 9 | 101 | 224 | 2,125 | 2,125 [1] | Published |
| `ESC12` | 14 | 299 | 1,403 | 1,675 | 1,675 [1] | Published |
| `br17.10` | 18 | 521 | 3,461 | 55 | 55 [1] | Published |
| `br17.12` | 18 | 500 | 3,154 | 55 | 55 [1] | Published |
| `ESC25` | 27 | 1,305 | 14,991 | 1,681 | 1,681 [1] | Published |
| `p43.4` | 44 | 2,170 | 22,191 | 83,005 | 83,005 [1] | Published |
| `rbg048a` | 50 | 3,681 | 54,834 | 351 | 351 [1] | Published |
| `ft53.4` | 54 | 3,299 | 40,155 | 14,425 | 14,425 [1] | Published |

These were solved to proven optimality with CPLEX, GAMSPy's default solver for this model. For `example`, the tests get the same cost with a separate method, dynamic programming. `ESC11` was also solved, with a cost of 2,075. The published list [1] doesn't have it, but the [TSPLIB documentation](https://web.archive.org/web/2023/http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp95.pdf) names the same value.

A larger problem, `ft70.4` with 71 nodes, has 5,771 variables and 96,108 constraints. Within a time limit of 30 minutes, CPLEX found a path with a cost of 53,707, and the lower bound was 51,965.74. So a gap of 3.2% was left. The best known cost is 53,530 [1].

## Source

- **Instances:** [TSPLIB](http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/), G. Reinelt, ["TSPLIB—A Traveling Salesman Problem Library"](https://doi.org/10.1287/ijoc.3.4.376), *ORSA Journal on Computing* 3 (1991), 376–384. They are downloaded from [a copy on GitHub](https://github.com/pdrozdowski/TSPLib.Net), because the official site was unreachable in December 2026.
- **License:** TSPLIB doesn't state one.
- **Problem:** L. F. Escudero, ["An inexact algorithm for the sequential ordering problem"](https://doi.org/10.1016/0377-2217(88)90333-5), *European Journal of Operational Research* 37(2) (1988), 236–249.
- **Formulation:** S. C. Sarin, H. D. Sherali and A. Bhootra, ["New tighter polynomial length formulations for the asymmetric traveling salesman problem with and without precedence constraints"](https://doi.org/10.1016/j.orl.2004.03.007), *Operations Research Letters* 33(1) (2005), 62–70.
- [1] **Published values:** TSPLIB, [best known solutions for sequential ordering problems](https://web.archive.org/web/20230519120122/http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/SOP.html), copy in the Internet Archive.
