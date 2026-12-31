# Cross-dock door assignment

In a cross-dock, goods are moved from incoming trucks directly to outgoing trucks. The incoming trucks use the strip doors on one side, and the outgoing trucks use the stack doors on the other side. Each door can handle a limited amount of goods. Give each truck a door so that the goods travel the shortest total distance.

This problem is also in MINLPLib, as the instances `crossdock` [1]. The instances and the problem are described by Guignard and others [2].

## Formulation

**Sets**

- $`I`$: origins. The goods of each one come with one incoming truck.
- $`J`$: destinations. The goods for each one leave with one outgoing truck.
- $`A`$: strip doors
- $`B`$: stack doors
- $`T \subseteq I \times J`$: pairs with goods to move (`trip` in the code)

**Parameters**

- $`f_{ij}`$: goods from origin $`i`$ to destination $`j`$ (`goods`)
- $`d_{ab}`$: distance between two doors (`distance`)
- $`s_a, r_b`$: capacity of a door (`strip_capacity`, `stack_capacity`)

**Variables**

- $`x_{ia} \in \{0, 1\}`$: 1 if origin $`i`$ uses strip door $`a`$ (`arrive`)
- $`y_{jb} \in \{0, 1\}`$: 1 if destination $`j`$ uses stack door $`b`$ (`depart`)
- $`z_{ijab} \ge 0`$: 1 if the goods from $`i`$ to $`j`$ go from door $`a`$ to door $`b`$ (`both`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i,j) \in T} \sum_{a \in A} \sum_{b \in B} f_{ij} d_{ab} z_{ijab} \\
\text{s.t.} \quad & \sum_{a \in A} x_{ia} = 1 && \forall i \\
& \sum_{b \in B} y_{jb} = 1 && \forall j \\
& \sum_{i \in I} \sum_{j \in J} f_{ij} x_{ia} \le s_a && \forall a \\
& \sum_{i \in I} \sum_{j \in J} f_{ij} y_{jb} \le r_b && \forall b \\
& \sum_{b \in B} z_{ijab} = x_{ia} && \forall (i, j) \in T, a \\
& \sum_{a \in A} z_{ijab} = y_{jb} && \forall (i, j) \in T, b
\end{aligned}
```

The constraints say, in order:

1. Each origin has one strip door.
2. Each destination has one stack door.
3. The strip doors can handle their goods.
4. The stack doors can handle their goods.
5. The goods of a pair come from the strip door of the origin.
6. The goods of a pair go to the stack door of the destination.

In MINLPLib's model, the distance of a pair is a product of two binary variables, $`x_{ia} y_{jb}`$. The variable $`z_{ijab}`$ replaces it, so this model is linear. It needs no binary $`z_{ijab}`$, because the last two constraints make it 1 for the two doors that are used.

## Run it

```bash
uv run python minlplib/cross_dock_door_assignment/gamspy_model.py              # example
uv run python minlplib/cross_dock_door_assignment/gamspy_model.py SetA_8x4S5
uv run python minlplib/cross_dock_door_assignment/gamspy_model.py SetA_15x7S30
```

`example`, `SetA_8x4S5` and `SetA_10x5S5` fit the demo license, and `SetA_15x7S30` needs a full license. [example](data/example.txt) is a small instance that we made up. The others are in an archive that the code downloads when it is first used, see [instances.csv](instances.csv).

The names of the others have the number of trucks on each side, the number of doors on each side, and how much more than needed the doors can handle in percent.

## Results

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `example` | 168 | 104 | 2,479 | 2,479 | Proven |
| `SetA_8x4S5` | 336 | 160 | 5,174 | 5,174 [2] | Published |
| `SetA_10x5S5` | 750 | 290 | 6,616 | 6,616 [2] | Published |
| `SetA_15x7S30` | 3,003 | 842 | 14,409 | 14,409 [1] | Published |

CPLEX proved that these solutions are optimal. All costs are integers, so it can stop when the gap is below 1. For `example`, the tests get the same cost with a separate method that tries all assignments.

MINLPLib's `crossdock_15x7` is `SetA_15x7S30`: the trucks, the doors and the capacities are the same. The best cost in the paper [2] is 14,414 for this instance.

## Source

- **Problem:** Guignard and others [2].
- **Data:** the [instances](https://drive.google.com/file/d/14Ii2t7mWOOTCXNKXKPa3UlEdw-zihJUI/view) of the same authors. The archive has 50 instances, and it states no license.

References:

1. MINLPLib, instance [`crossdock_15x7`](https://www.minlplib.org/crossdock_15x7.html).
2. M. Guignard, P. M. Hahn, A. A. Pessoa and D. Cardoso da Silva, ["Algorithms for the cross-dock door assignment problem"](https://optimization-online.org/2012/06/3509/), Optimization Online, 2012.
