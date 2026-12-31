# Quadratic assignment

A number of facilities, such as the departments of a hospital, must be placed at the same number of locations. Goods flow between the facilities. Place them so that the total cost, which is the flow times the distance it travels, is as low as possible [1].

The cost of placing one facility depends on where the others are, so the objective multiplies pairs of decisions. The two formulations here differ in how they handle those products.

| Formulation | File | How it handles the products |
|---|---|---|
| Quadratic [1] | [gamspy_model.py](gamspy_model.py) | Keeps them in the objective |
| Linearized [2] | [linearized.py](linearized.py) | Replaces each one with a variable |

The quadratic model is much smaller, but that doesn't make it faster: CPLEX proves `nug12` optimal within a minute with the linearized model, but not with the quadratic one.

## Quadratic formulation

**Sets**

- $`i, j \in I`$: facilities
- $`k, l \in K`$: locations, as many as there are facilities

**Parameters**

- $`f_{ij} \ge 0`$: flow from facility $`i`$ to facility $`j`$
- $`d_{kl} \ge 0`$: distance from location $`k`$ to location $`l`$

**Variables**

- $`x_{ik} \in \{0, 1\}`$: 1 if facility $`i`$ is placed at location $`k`$ (`assign` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i,j \in I} \sum_{k,l \in K} f_{ij} d_{kl} x_{ik} x_{jl} \\
\text{s.t.} \quad & \sum_{k \in K} x_{ik} = 1 && \forall i \in I \\
& \sum_{i \in I} x_{ik} = 1 && \forall k \in K
\end{aligned}
```

The objective isn't convex, so the solver matters. GAMSPy's default solver for this type of model, SBB, stopped at a cost of 13,578 for `chr12a`, where the optimum is 9,552. The code selects CPLEX, which proves the optimum.

## Linearized formulation

This is the linearization of Adams and Johnson [2], with product variables only where they are needed. Let $`P`$ be the pairs of facilities $`i < j`$ with $`f_{ij} + f_{ji} > 0`$. The other pairs don't affect the cost.

**Additional variables**

- $`y_{ikjl} \ge 0`$ for $`(i,j) \in P`$ and $`k \ne l`$: 1 if facility $`i`$ is placed at $`k`$ and facility $`j`$ at $`l`$ (`both` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i,j) \in P} \sum_{k \ne l} (f_{ij} d_{kl} + f_{ji} d_{lk}) y_{ikjl} \\
\text{s.t.} \quad & \sum_{k \in K} x_{ik} = 1 && \forall i \in I \\
& \sum_{i \in I} x_{ik} = 1 && \forall k \in K \\
& \sum_{l \ne k} y_{ikjl} = x_{ik} && \forall (i,j) \in P,\ k \in K \\
& \sum_{k \ne l} y_{ikjl} = x_{jl} && \forall (i,j) \in P,\ l \in K
\end{aligned}
```

If $`i`$ is placed at $`k`$ and $`j`$ at $`l`$, the last two constraints leave $`y_{ikjl} = 1`$ as the only possibility for that pair, so the cost is exactly that of the quadratic model.

## Run it

```bash
uv run python qaplib/quadratic_assignment/gamspy_model.py        # quadratic, chr12a
uv run python qaplib/quadratic_assignment/linearized.py          # linearized, chr12a
uv run python qaplib/quadratic_assignment/linearized.py nug12    # needs a full license
```

The first two fit the demo license. [instances.csv](instances.csv) lists all 64 instances, with 12 to 40 facilities. The instances that these models were tested on are below.

## Results

CPLEX solved every instance below to proven optimality.

| Formulation | Instance | Facilities | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| Quadratic | `chr12a` | 12 | 144 | 24 | 9,552 | 9,552 [3] | Published |
| Quadratic | `scr12` | 12 | 144 | 24 | 31,410 | 31,410 [3] | Published |
| Linearized | `chr12a` | 12 | 1,596 | 288 | 9,552 | 9,552 [3] | Published |
| Linearized | `nug12` | 12 | 6,084 | 1,104 | 578 | 578 [3] | Published |
| Linearized | `scr12` | 12 | 3,840 | 696 | 31,410 | 31,410 [3] | Published |
| Linearized | `chr15a` | 15 | 3,165 | 450 | 9,896 | 9,896 [3] | Published |

## Source

- **Instances:** [QAPLIB](https://coral.ise.lehigh.edu/data-sets/qaplib/), R. E. Burkard, S. E. Karisch and F. Rendl, ["QAPLIB – A Quadratic Assignment Problem Library"](https://doi.org/10.1023/A:1008293323270), *Journal of Global Optimization* 10 (1997), 391–403. They are downloaded from [a copy on GitHub](https://github.com/samiran-kawtikwar/QAPLIB-instances) that adds the best known cost to each file. The copy says that every file lists the flows first, but in 15 of them the distances come first. The data loader corrects that.
- **Authors of the instances above:** `chr12a` and `chr15a` [Christofides and Benavent (1989)](https://doi.org/10.1287/opre.37.5.760), `nug12` [Nugent, Vollmann and Ruml (1968)](https://doi.org/10.1287/opre.16.1.150), `scr12` [Scriabin and Vergin (1975)](https://doi.org/10.1287/mnsc.22.2.172).
- **License:** the copy is under the [Apache License 2.0](../DATA_LICENSE). QAPLIB's page of instances doesn't state one.
- **Not included:** instances that the copy leaves out, such as the `bur`, `lipa` and `sko` families.

References:

1. T. C. Koopmans and M. Beckmann, ["Assignment Problems and the Location of Economic Activities"](https://doi.org/10.2307/1907742), *Econometrica* 25 (1957), 53–76.
2. W. P. Adams and T. A. Johnson, ["Improved Linear Programming-Based Lower Bounds for the Quadratic Assignment Problem"](https://doi.org/10.1090/dimacs/016/02), *DIMACS Series in Discrete Mathematics and Theoretical Computer Science* 16 (1994), 43–75.
3. QAPLIB, [problem instances and solutions](https://coral.ise.lehigh.edu/data-sets/qaplib/qaplib-problem-instances-and-solutions/), values marked "OPT".
