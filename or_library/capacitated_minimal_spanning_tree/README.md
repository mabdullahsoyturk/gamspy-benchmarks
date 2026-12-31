# Capacitated minimal spanning tree

Customers must be connected to a center, for example with cables. A customer can be connected to the center directly, or through other customers. But each connection at the center can only serve a limited demand. Choose the connections so that their total cost is as small as possible.

- **Tree:** there is exactly one way from the center to each customer. Without the limit, this would be the minimal spanning tree problem, which is easy to solve.
- **Capacity:** all customers that use the same connection at the center form a branch. Their total demand can't be more than the capacity.
- **Costs:** a connection costs the same in both directions.

## Formulation

Think of goods that flow from the center to the customers. So each connection has a direction, away from the center.

**Sets**

- $`i, j \in I`$: places. Place 0 is the center, and $`C = I \setminus \{0\}`$ are the customers (`customer` in the code)
- $`L`$: connections $`(i, j)`$ from $`i \in I`$ to $`j \in C`$ that can be used (`link` in the code)

**Parameters**

- $`c_{ij}`$: cost of a connection between $`i`$ and $`j`$ (`cost` in the code)
- $`q_i > 0`$: demand of customer $`i`$, and $`q_0 = 0`$ (`demand` in the code)
- $`Q`$: capacity of a branch (`data.capacity` in the code)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if $`j`$ gets its goods from $`i`$ (`use` in the code)
- $`f_{ij} \ge 0`$: flow of goods from $`i`$ to $`j`$ (`flow` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j) \in L} c_{ij} x_{ij} \\
\text{s.t.}\quad & \sum_{i : (i,j) \in L} x_{ij} = 1 && j \in C \\
& \sum_{i : (i,j) \in L} f_{ij} - \sum_{i : (j,i) \in L} f_{ji} = q_j && j \in C \\
& f_{ij} \le (Q - q_i)\, x_{ij} && (i,j) \in L \\
& f_{ij} \ge q_j x_{ij} && (i,j) \in L \\
& \sum_{j \in C} x_{0j} \ge \left\lceil \tfrac{1}{Q} \sum_{i \in C} q_i \right\rceil
\end{aligned}
```

- **Tree:** each customer gets its goods from exactly one place. It keeps its demand and passes on the rest. This also forbids circles without the center, because no goods could get there. That is why each demand must be positive.
- **Capacity:** goods only flow through connections that are used. A connection carries at most $`Q`$, and customer $`i`$ has already kept its own demand before the goods go on to $`j`$.
- **Help for the solver:** the last two constraints follow from the others, but the solver is often faster with them, mainly for the `te` problems. The first says that $`j`$ needs at least its own demand. The second says that the center needs enough branches for the total demand.

Many connections are never needed, so $`L`$ leaves them out:

- If $`c_{ij} \ge c_{0j}`$ for two customers, then $`j`$ can be connected to the center instead. This doesn't cost more, and the branches only get smaller.
- If $`q_i + q_j > Q`$, then the two customers can't be in the same branch.

## Run it

```bash
uv run python or_library/capacitated_minimal_spanning_tree/gamspy_model.py              # tc40-1-10
uv run python or_library/capacitated_minimal_spanning_tree/gamspy_model.py tc80-2-20    # tc80-2 with a capacity of 20
uv run python or_library/capacitated_minimal_spanning_tree/gamspy_model.py cm50r4-800   # another file
```

The last number in a name is the capacity, because the files don't have it. `tc40-1-10` and `cm50r4-800` fit the demo license, but `tc80-2-20` doesn't.

## Data

| Problems | Customers | Demands | Capacities | Center |
|---|---|---|---|---|
| `tc40`, `tc80`, `tc120`, `tc160` | 40 to 160 | 1 | 3, 5 or 10 for 40 customers, otherwise 5, 10 or 20 | in the middle, but not in `tc160-1` |
| `te40`, `te80`, `te120`, `te160` | 40 to 160 | 1 | the same | in a corner |
| `cm50`, `cm100`, `cm200` | 49 to 199 | 1 to 100 | 200, 400 or 800 | no positions, the costs are random |

OR-Library also has an older file, `capmst1`, with some of the `tc` and `te` problems. But those with 80 customers have mistakes: a connection can have different costs in the two directions. So we use the corrected files from `capmstnew`. Two of its problems, `te40-7` and `te40-9`, still have small differences of this kind, and our code rejects them.

## Results

CPLEX, GAMSPy's default solver for this model, solved all problems in this table to proven optimality.

| Problem | Customers | Capacity | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `tc40-1-10` | 40 | 10 | 994 | 1,075 | 498 | 498 | Proven |
| `tc80-2-20` | 80 | 20 | 3,604 | 3,765 | 820 | 820 [2, Table 5] | Published |
| `cm50r4-800` | 49 | 800 | 1,786 | 1,885 | 471 | 471 [2, Table 5] | Published |

For most problems that we tried, our result is the same as in [2]. But for `tc80-3-20`, Table 5 says that 824 is optimal, and we get 828. We checked this with a second model and another solver, so the paper either has a misprint or used other data.

`tc120-1-20` with 120 customers has 8,284 variables and 8,525 constraints. CPLEX found a tree with a total cost of 768 within a time limit of 30 minutes. This is the optimal value in [2], but CPLEX didn't prove it: the lower bound was 760.54, so a gap of 1.0% was left.

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capmstinfo.html), under the [MIT license](../DATA_LICENSE).
- **Formulation:** a flow model like the one in [1].

References:

1. B. Gavish, ["Formulations and Algorithms for the Capacitated Minimal Directed Tree Problem"](https://doi.org/10.1145/322358.322367), *Journal of the ACM* 30(1) (1983), 118–132.
2. E. Uchoa, R. Fukasawa, J. Lysgaard, A. Pessoa, M. Poggi de Aragão and D. Andrade, ["Robust branch-cut-and-price for the Capacitated Minimum Spanning Tree problem over a large extended formulation"](https://doi.org/10.1007/s10107-006-0043-y), *Mathematical Programming* 112(2) (2008), 443–472.
