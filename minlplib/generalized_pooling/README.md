# Generalized pooling

Several feeds with different qualities flow through pools into products. In a pool, the feeds are mixed, so everything that leaves a pool has the same quality. A pool can also be a treatment plant that removes a part of a contaminant. Choose which pools and pipes to build, and find the flows, so that all products have the right quality and the cost is as small as possible.

These are the instances `genpooling_lee1`, `genpooling_lee2` and `genpooling_meyer04` of MINLPLib [1].

## Formulation

**Sets**

- $`I, P, J`$: feeds, pools and products
- $`N = I \cup P \cup J`$: nodes
- $`(n, m) \in L`$: possible pipes
- $`k \in K`$: qualities, such as the concentration of a contaminant

**Parameters**

- $`c_{nm}, h_{nm}`$: cost of a unit of flow, and cost of building a pipe (`unit_cost` and `build_cost`)
- $`g_n`$: cost of using a feed or a pool (`use_cost`)
- $`b_p`$: cost of a unit that flows through a pool (`pool_cost`)
- $`\pi_j, D_j`$: price and amount of a product (`price` and `demand`)
- $`q_{ik}`$: quality of a feed (`feed_quality`)
- $`\beta_{pk}`$: share of a quality value that is left after a pool (`keep`)
- $`Q^L_{jk}, Q^U_{jk}`$: limits for a product (`lowest` and `highest`)
- $`S_n`$: most that can flow through a feed or a pool (`most`)
- $`l_{nm}, U_{nm}`$: smallest and largest flow of a pipe (`least_flow` and `max_flow`)

**Variables**

- $`f_{nm} \ge 0`$: flow (`flow`)
- $`y_{nm} \in \{0, 1\}`$: 1 if the pipe is built (`build`)
- $`u_n \in \{0, 1\}`$: 1 if the feed or the pool is used (`use`)
- $`x_{pk} \ge 0`$: quality after a pool (`quality`)
- $`w_{pmk} \ge 0`$: quality of a pool times the flow in a pipe (`load`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(n,m) \in L} (c_{nm} f_{nm} + h_{nm} y_{nm}) + \sum_{n \in I \cup P} g_n u_n + \sum_{p \in P} b_p \sum_{m} f_{pm} - \sum_{j \in J} \pi_j D_j \\
\text{s.t.} \quad & \sum_{m} f_{nm} \le S_n u_n && \forall n \in I \cup P \\
& \sum_{m} f_{mp} = \sum_{m} f_{pm} && \forall p \in P \\
& \sum_{m} f_{mj} = D_j && \forall j \in J \\
& \sum_{m} w_{pmk} = \beta_{pk} A_{pk} && \forall p \in P,\ k \in K \\
& Q^L_{jk} D_j \le A_{jk} \le Q^U_{jk} D_j && \forall j \in J,\ k \in K \\
& l_{nm} y_{nm} \le f_{nm} \le U_{nm} y_{nm} && \forall (n, m) \in L \\
& w_{pmk} = x_{pk} f_{pm} && \forall (p, m) \in L,\ k \in K
\end{aligned}
```

Here, $`A_{nk} = \sum_{i \in I} q_{ik} f_{in} + \sum_{p \in P} w_{pnk}`$ is everything that arrives at a node.

**How the code solves it.** Only the last constraint is not linear. The code replaces it by a linear relaxation:

1. Split the range of each quality $`x_{pk}`$ into 8 intervals. A binary variable for each interval says if the quality is in it.
2. In a small interval, $`w_{pmk}`$ must be close to the flow times the ends of the interval. This gives four linear inequalities, which are called McCormick inequalities.
3. Solve this model with CPLEX. Its cost is a lower bound for the real cost. It also chooses the pools and the pipes.
4. Keep these pools and pipes, and solve the exact model with CONOPT.

If both costs are the same, the solution is proven to be optimal.

**The two groups of instances**

- **Lee** [3]: feeds and pools have a fixed cost. The products must have an exact quality, so $`Q^L = Q^U`$. The cost is negative, because the products are sold.
- **Meyer** [4]: feeds of waste water go through treatment plants. The only product is the clean water. All feeds must be treated, so its demand is the sum of the feeds. Pipes can also connect two pools, or a feed with the product. Their cost depends on the distance. A treated quality can be very small, so the intervals are smaller there.

## Run it

```bash
uv run python minlplib/generalized_pooling/gamspy_model.py              # genpooling_lee1
uv run python minlplib/generalized_pooling/gamspy_model.py lee2
uv run python minlplib/generalized_pooling/gamspy_model.py meyer4
```

All three fit the demo license. The numbers are in the folder [data](data), so there is no `instances.csv`.

## Results

| Instance | Feeds | Pools | Products | Variables | Constraints | Cost | Lower bound | Reference value | Type |
|---|---|---|---|---|---|---|---|---|---|
| `genpooling_lee1` | 5 | 4 | 3 | 417 | 420 | -4,640.082 | -4,717.013 | -4,640.082 [1] | Published |
| `genpooling_lee2` | 5 | 4 | 3 | 589 | 590 | -3,849.265 | -3,882.374 | -3,849.265 [1] | Published |
| `genpooling_meyer04` | 7 | 4 | 1 | 737 | 676 | 1,086,187.137 | 1,086,187.137 | 1,086,187.137 [1] | Published |

The sizes are the ones of the relaxation. The exact models have 105, 121 and 173 variables.

For `genpooling_meyer04`, the lower bound is the same as the cost, so our solution is proven to be optimal. For the two others, the bound is about 1 to 2% lower. MINLPLib says that these solutions are optimal, too.

MINLPLib also has `genpooling_meyer10` and `genpooling_meyer15`, with 10 and 15 pools. They aren't included, because CPLEX needs too long for their relaxations.

## Source

- **Problem and data:** Misener and Floudas [2]. The numbers are from their files `generalizedpooling_lee1.gms`, `generalizedpooling_lee2.gms` and `generalizedpooling_meyer4.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.
- **Origin of the instances:** Lee and Grossmann [3], and Meyer and Floudas [4]. We had no access to these papers.

References:

1. MINLPLib, instances [`genpooling_lee1`](https://www.minlplib.org/genpooling_lee1.html), [`genpooling_lee2`](https://www.minlplib.org/genpooling_lee2.html) and [`genpooling_meyer04`](https://www.minlplib.org/genpooling_meyer04.html).
2. R. Misener and C. A. Floudas, "Generalized Pooling Problem", [minlp.org, problem 123](https://www.minlp.org/library/problem/index.php?i=123) (2011).
3. S. Lee and I. E. Grossmann, "Global optimization of nonlinear generalized disjunctive programming with bilinear equality constraints: applications to process networks", *Computers & Chemical Engineering* 27, 11 (2003), pages 1557-1575.
4. C. A. Meyer and C. A. Floudas, "Global optimization of a combinatorially complex generalized pooling problem", *AIChE Journal* 52, 3 (2006), pages 1027-1037.
