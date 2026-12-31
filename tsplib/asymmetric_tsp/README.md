# Asymmetric TSP

The traveling salesman problem: given the distances between cities, find the shortest round trip that visits every city exactly once. It is asymmetric because the distance from one city to another can be different from the way back, for example in a city with one-way streets.

The hard part is preventing *subtours*, which are separate round trips that each visit only some of the cities. This model solves the problem repeatedly and forbids the subtours it finds. The [symmetric TSP](../symmetric_tsp/README.md) has the same method for distances without a direction.

## Formulation

**Sets**

- $`i, j \in I`$: cities
- $`S \in \mathcal{S}`$: subtours found so far, each one a set of cities (`s` and `inside` in the code)

**Parameters**

- $`d_{ij}`$: distance from city $`i`$ to city $`j`$ (`distance` in the code)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the trip goes directly from city $`i`$ to city $`j`$ (`travel` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \ne j} d_{ij} x_{ij} \\
\text{s.t.} \quad & \sum_{j \ne i} x_{ij} = 1 && \forall i \in I \\
& \sum_{i \ne j} x_{ij} = 1 && \forall j \in I \\
& \sum_{i, j \in S : i \ne j} x_{ij} \le |S| - 1 && \forall S \in \mathcal{S}
\end{aligned}
```

1. Start with $`\mathcal{S}`$ empty and solve the model.
2. If the solution is a single trip, it is optimal. Every constraint added so far holds for every valid trip, so no shorter one was cut off.
3. Otherwise, add its subtours to $`\mathcal{S}`$ and solve again.

Without the last constraint, the model is an [assignment problem](../../or_library/assignment/README.md). How many rounds are needed depends on the instance: 4 for `ftv33`, but 19 for `p43`.

## Run it

```bash
uv run python tsplib/asymmetric_tsp/gamspy_model.py           # example, 14 cities
uv run python tsplib/asymmetric_tsp/gamspy_model.py ftv33     # 34 cities
uv run python tsplib/asymmetric_tsp/gamspy_model.py ftv170    # 171 cities, needs a full license
```

The demo license allows up to 45 cities. [example](data/example.atsp) is a small instance that we made up. [instances.csv](instances.csv) lists all 19 instances of TSPLIB, which the code downloads when they are first used. The published list also has `ftv90` to `ftv160`, but there are no files for them.

## Results

Every instance below was solved to proven optimality with CPLEX, GAMSPy's default solver for this model. The model starts with the constraints listed here, and each round adds more.

| Instance | Cities | Variables | Constraints | Trip length | Reference value | Type |
|---|---|---|---|---|---|---|
| `example` | 14 | 182 | 28 | 371 | 371 | Proven |
| `br17` | 17 | 272 | 34 | 39 | 39 [1] | Published |
| `ftv33` | 34 | 1,122 | 68 | 1,286 | 1,286 [1] | Published |
| `ftv38` | 39 | 1,482 | 78 | 1,530 | 1,530 [1] | Published |
| `p43` | 43 | 1,806 | 86 | 5,620 | 5,620 [1] | Published |
| `ry48p` | 48 | 2,256 | 96 | 14,422 | 14,422 [1] | Published |
| `ft53` | 53 | 2,756 | 106 | 6,905 | 6,905 [1] | Published |
| `ft70` | 70 | 4,830 | 140 | 38,673 | 38,673 [1] | Published |
| `kro124p` | 100 | 9,900 | 200 | 36,230 | 36,230 [1] | Published |
| `ftv170` | 171 | 29,070 | 342 | 2,755 | 2,755 [1] | Published |

For `example`, the tests get the same length with a separate method, dynamic programming. The other instances with names that start with `ftv` were also solved, and all lengths are equal to the published ones.

**Harder instances:** `rbg323`, `rbg358`, `rbg403` and `rbg443` have many equally short solutions, so the model can find new subtours in every round. We stopped each of them after more than 20 rounds. The length was already equal to the published one, but there was still more than one trip.

## Source

- **Instances:** [TSPLIB](http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/), G. Reinelt, ["TSPLIB—A Traveling Salesman Problem Library"](https://doi.org/10.1287/ijoc.3.4.376), *ORSA Journal on Computing* 3 (1991), 376–384. They are downloaded from [a copy on GitHub](https://github.com/pdrozdowski/TSPLib.Net), because the official site was unreachable in December 2026.
- **Contributors, as named in the files:** Fischetti, except for `br17` (Repetto), `p43` (Repetto and Pekny) and the four `rbg` instances (Ascheuer).
- **License:** TSPLIB doesn't state one.
- **Formulation:** G. Dantzig, R. Fulkerson and S. Johnson, ["Solution of a Large-Scale Traveling-Salesman Problem"](https://doi.org/10.1287/opre.2.4.393), *Journal of the Operations Research Society of America* 2 (1954), 393–410. They forbid subtours in the same way, for the symmetric problem.
- [1] **Published values:** TSPLIB, [best known solutions for asymmetric TSPs](https://web.archive.org/web/20230519120135/http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/ATSP.html), copy in the Internet Archive.
