# Hamiltonian cycle

Given a network of nodes and edges, is there a round trip along the edges that visits every node exactly once? Such a trip is called a Hamiltonian cycle.

There are no distances here. The question is only if such a trip exists. The hard part is preventing *subtours*, which are separate round trips that each visit only some of the nodes. This model is solved repeatedly, and forbids the subtours it finds. The [symmetric TSP](../symmetric_tsp/README.md) has the same method for the shortest trip.

## Formulation

**Sets**

- $`i, j \in I`$: nodes
- $`(i, j) \in E`$: edges, each one once with $`i < j`$ (`edges` in the code)
- $`S \in \mathcal{S}`$: subtours found so far, each one a set of nodes (`s` and `inside` in the code)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the trip uses the edge between nodes $`i`$ and $`j`$ (`use` in the code)

**Model**

```math
\begin{aligned}
\text{find} \quad & x \\
\text{s.t.} \quad & \sum_{j : (i,j) \in E} x_{ij} + \sum_{j : (j,i) \in E} x_{ji} = 2 && \forall i \in I \\
& \sum_{(i,j) \in E : i, j \in S} x_{ij} \le |S| - 1 && \forall S \in \mathcal{S}
\end{aligned}
```

1. Start with $`\mathcal{S}`$ empty and solve the model.
2. If the solution is a single trip, it is a Hamiltonian cycle.
3. If the model is infeasible, there is no Hamiltonian cycle, because every constraint so far holds for every round trip through all nodes.
4. Otherwise, add the subtours to $`\mathcal{S}`$ and solve again.

## Run it

```bash
uv run python tsplib/hamiltonian_cycle/gamspy_model.py            # example, 200 nodes
uv run python tsplib/hamiltonian_cycle/gamspy_model.py alb1000    # 1,000 nodes
uv run python tsplib/hamiltonian_cycle/gamspy_model.py alb5000    # 5,000 nodes, needs a full license
```

`example` and `alb1000` fit the demo license, but the other instances don't. [example](data/example.hcp) is a small instance that we made up. [instances.csv](instances.csv) lists all nine instances of TSPLIB, which the code downloads when they are first used.

## Results

For every instance, the model found a Hamiltonian cycle with CPLEX, GAMSPy's default solver for this model. We made `example` from a cycle and 120 other edges, and TSPLIB has a file with a cycle for each of its instances. So they were all known to have one. A trip can be different from the one in the file, because there can be many. The model starts with the constraints listed here, and each round adds more.

| Instance | Nodes | Variables | Constraints | Result | Reference value | Type |
|---|---|---|---|---|---|---|
| `example` | 200 | 320 | 200 | Found | Exists | Proven |
| `alb1000` | 1,000 | 1,998 | 1,000 | Found | Exists [1] | Published |
| `alb2000` | 2,000 | 3,996 | 2,000 | Found | Exists [1] | Published |
| `alb3000a` | 3,000 | 5,999 | 3,000 | Found | Exists [1] | Published |
| `alb3000b` | 3,000 | 5,997 | 3,000 | Found | Exists [1] | Published |
| `alb3000c` | 3,000 | 5,996 | 3,000 | Found | Exists [1] | Published |
| `alb3000d` | 3,000 | 5,993 | 3,000 | Found | Exists [1] | Published |
| `alb3000e` | 3,000 | 5,996 | 3,000 | Found | Exists [1] | Published |
| `alb4000` | 4,000 | 7,997 | 4,000 | Found | Exists [1] | Published |
| `alb5000` | 5,000 | 9,999 | 5,000 | Found | Exists [1] | Published |

The file of `alb4000` also has two edges that must be in the cycle. The model doesn't need them, because they are the only two edges of node 4000, so every cycle has them.

The tests also have a small network without a Hamiltonian cycle, the Petersen graph.

## Source

- [1] **Instances and known cycles:** [TSPLIB](http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/), G. Reinelt, ["TSPLIB—A Traveling Salesman Problem Library"](https://doi.org/10.1287/ijoc.3.4.376), *ORSA Journal on Computing* 3 (1991), 376–384. They are downloaded from [a copy on GitHub](https://github.com/pdrozdowski/TSPLib.Net/tree/5cb1449963fa56176c062ff806eb831dcbc07c54/TSPLIB95/hcp), because the official site was unreachable in December 2026.
- **Contributor, as named in the files:** Erbacci.
- **License:** TSPLIB doesn't state one.
- **Not included:** `tspleap.c`, a program that makes traveling salesman problems from the moves of a chess piece.
- **Formulation:** G. Dantzig, R. Fulkerson and S. Johnson, ["Solution of a Large-Scale Traveling-Salesman Problem"](https://doi.org/10.1287/opre.2.4.393), *Journal of the Operations Research Society of America* 2 (1954), 393–410. They forbid subtours in the same way.
