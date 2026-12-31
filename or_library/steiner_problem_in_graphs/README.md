# Steiner problem in graphs

Connect some nodes of a graph, the *terminals*, at the lowest cost. Each edge has a cost. The network can also go through other nodes if this makes it cheaper.

- **Example:** connect some towns with cables along existing roads. The cables may pass other places.
- **Special cases:** with two terminals, this is the shortest path problem. If all nodes are terminals, it is the minimal spanning tree problem. Both are easy, but the problems between them are hard.

## Formulation

The network can use each edge in one of two directions, away from the first terminal.

**Sets**

- $`i, j \in N`$: nodes
- $`A`$: edges from $`i`$ to $`j`$, in both directions (`arc` in the code)
- $`k \in K \subset N`$: terminals, but not the first one

**Parameters**

- $`c_{ij} > 0`$: cost of the edge from $`i`$ to $`j`$ (`cost` in the code)
- $`b_{ki}`$: 1 if $`i`$ is the first terminal, −1 if $`i = k`$, and 0 for all other nodes (`balance` in the code)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the network has the edge from $`i`$ to $`j`$ (`use` in the code)
- $`y_{kij} \ge 0`$: 1 if the way from the first terminal to $`k`$ goes from $`i`$ to $`j`$ (`way` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j) \in A} c_{ij} x_{ij} \\
\text{s.t.}\quad & \sum_{j : (i,j) \in A} y_{kij} - \sum_{j : (j,i) \in A} y_{kji} = b_{ki} && k \in K,\ i \in N \\
& y_{kij} \le x_{ij} && k \in K,\ (i,j) \in A
\end{aligned}
```

- **Ways:** there is a way from the first terminal to each other one. So the network connects all terminals.
- **Edges:** the ways only use edges of the network. Several ways can share an edge, but its cost counts only once.

The ways are continuous variables. Even if a way is split into fractions, all of its parts only use edges of the network. So there is also a whole way, and the cost stays the same.

This model has many variables, because each terminal has its own way. In return, its linear relaxation, which allows fractions of edges, is strong: for all `steinb` problems, it already has the optimal value, and for `dv80-2` it is 4,289 instead of 4,310. The [rectilinear Steiner problem](../rectilinear_steiner/README.md) uses the same model on a grid.

## Run it

```bash
uv run python or_library/steiner_problem_in_graphs/gamspy_model.py            # steinb1, 50 nodes
uv run python or_library/steiner_problem_in_graphs/gamspy_model.py steinc2    # 500 nodes
uv run python or_library/steiner_problem_in_graphs/gamspy_model.py dv80-1     # 80 nodes
```

`steinb1` and `dv80-1` fit the demo license. `steinc2` doesn't.

## Data

There are 81 files:

| Files | Problems | Nodes | Edges | Terminals |
|---|---|---|---|---|
| `steinb1` to `steinb18` | 18 | 50 to 100 | 63 to 200 | 9 to 50 |
| `steinc1` to `steinc20` | 20 | 500 | 625 to 12,500 | 5 to 250 |
| `steind1` to `steind20` | 20 | 1,000 | 1,250 to 25,000 | 5 to 500 |
| `steine1` to `steine20` | 20 | 2,500 | 3,125 to 62,500 | 5 to 1,250 |
| `dv80` | 100 | 80 | 120 to 3,160 | 6 to 20 |
| `dv160` | 100 | 160 | 240 to 12,720 | 7 to 40 |
| `dv320` | 100 | 320 | 480 to 51,040 | 8 to 80 |

The files `dv80`, `dv160` and `dv320` have 100 problems each. Their costs are chosen so that the problems are hard. The number at the end of a name is the number of the problem in its file, such as `dv80-1`.

## Results

CPLEX, GAMSPy's default solver for this model, solved all problems in this table to proven optimality. The published optimal values come from [1].

| Problem | Nodes | Edges | Terminals | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `steinb1` | 50 | 63 | 9 | 1,134 | 1,408 | 82 | 82 | Published |
| `steinb18` | 100 | 200 | 50 | 20,000 | 24,500 | 218 | 218 | Published |
| `steinc2` | 500 | 625 | 10 | 12,500 | 15,750 | 144 | 144 | Published |
| `steinc5` | 500 | 625 | 250 | 312,500 | 435,750 | 1,579 | 1,579 | Published |
| `steinc10` | 500 | 1,000 | 250 | 500,000 | 622,500 | 1,093 | 1,093 | Published |
| `steine1` | 2,500 | 3,125 | 5 | 31,250 | 35,000 | 111 | 111 | Published |
| `dv80-1` | 80 | 120 | 6 | 1,440 | 1,600 | 1,787 | 1,787 | Published |
| `dv80-2` | 80 | 632 | 20 | 25,280 | 25,536 | 4,310 | 4,310 | Published |

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/steininfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin of `steinb` to `steine`:** J. E. Beasley, ["An SST-based algorithm for the Steiner problem in graphs"](https://doi.org/10.1002/net.3230190102), *Networks* 19(1) (1989), 1–16.
- **Origin of `dv`:** C. Duin and S. Voß, ["Efficient path and vertex exchange in Steiner tree algorithms"](https://doi.org/10.1002/(SICI)1097-0037(199703)29:2%3C89::AID-NET3%3E3.0.CO;2-7), *Networks* 29(2) (1997), 89–105.
- **Formulation:** the usual model with one flow for each terminal.
- [1] **Reference values:** T. Koch, A. Martin and S. Voß, [SteinLib](https://steinlib.zib.de/steinlib.php), test sets [B](https://steinlib.zib.de/showset.php?B), [C](https://steinlib.zib.de/showset.php?C), [E](https://steinlib.zib.de/showset.php?E) and [I080](https://steinlib.zib.de/showset.php?I080). There, `dv80-1` is called `i080-001`, and `dv80-2` is `i080-344`.
