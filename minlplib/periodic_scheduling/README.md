# Periodic scheduling of continuous multiproduct plants

A plant makes several products in several stages, one after the other. Each stage has one machine, which works without a break and must be cleaned between two products. The same schedule is repeated again and again. Choose the order of the products, the length of the cycle and how much to make, so that the profit in an hour is as large as possible.

A long cycle needs less cleaning. But then the tanks between the stages must be larger, and the final products are stored for longer.

These are the instances `multiplants_mtg2`, `multiplants_mtg5` and `multiplants_mtg6` of MINLPLib [1].

## Formulation

**Sets**

- $`i, j \in I`$: products
- $`k \in K`$: stages. The last one is $`\ell`$.

**Parameters**

- $`p_i, D_i`$: price, and least amount to sell in an hour (`price` and `demand` in the code)
- $`R_{ik}`$: most that the stage can make in an hour (`max_rate`)
- $`\tau_{kij}`$: hours of cleaning between the products $`i`$ and $`j`$ (`changeover`)
- $`c_i`$: cost of an hour of cleaning after product $`i`$ (`changeover_cost`)
- $`a, b`$: cost of a tank for each kg that it can hold, which is paid once in each cycle, and of storing one kg of a final product for an hour (`tank_cost` and `storage_cost`)
- $`L, U`$: shortest and longest cycle (`min_cycle` and `max_cycle`)

**Variables**

- $`y_{kij} \in \{0, 1\}`$: 1 if product $`j`$ comes right after $`i`$ in this stage (`follows`)
- $`z_{ki} \in \{0, 1\}`$: 1 if $`i`$ is the last product that starts in the cycle (`last`)
- $`L \le H \le U`$: length of the cycle in hours (`cycle`)
- $`s_{ik}, d_{ik} \ge 0`$: start and duration (`start` and `duration`)
- $`D_i \le r_{ik} \le R_{ik}`$: amount made in an hour while the stage works on the product (`rate`)
- $`x_i \ge D_i`$: amount sold in an hour (`sales`)
- $`u_{ik}, v_{ik} \ge 0`$: most that a stage is ahead of the next one, or behind it (`surplus` and `deficit`)

The end of a product in a stage is $`f_{ik} = s_{ik} + d_{ik}`$.

**Model**

```math
\begin{aligned}
\max \quad & \sum_{i \in I} p_i x_i - \frac{1}{H} \left( \sum_{k \in K} \sum_{i \ne j} c_i \tau_{kij} y_{kij} + a \sum_{i \in I} \sum_{k \ne \ell} (u_{ik} + v_{ik}) \right) - b \sum_{i \in I} \frac{x_i (H - d_{i\ell})}{2} \\
\text{s.t.} \quad & \sum_{j \ne i} y_{kij} = 1, \quad \sum_{j \ne i} y_{kji} = 1 && \forall k \in K,\ i \in I \\
& \sum_{i \in I} z_{ki} = 1 && \forall k \in K \\
& s_{jk} \ge f_{ik} + \tau_{kij} - U (1 - y_{kij}) - U z_{ki} && \forall k \in K,\ i \ne j \\
& s_{jk} + H \ge f_{ik} + \tau_{kij} - U (1 - y_{kij}) && \forall k \in K,\ i \ne j \\
& H = \sum_{i \in I} d_{ik} + \sum_{i \ne j} \tau_{kij} y_{kij} && \forall k \in K \\
& s_{ik} \le H && \forall i \in I,\ k \in K \\
& r_{ik} d_{ik} = x_i H && \forall i \in I,\ k \in K \\
& u_{ik} \ge r_{ik} (s_{i,k+1} - s_{ik}), \quad u_{ik} \ge r_{i,k+1} (f_{i,k+1} - f_{ik}) && \forall i \in I,\ k \ne \ell \\
& v_{ik} \ge r_{i,k+1} (s_{ik} - s_{i,k+1}), \quad v_{ik} \ge r_{ik} (f_{ik} - f_{i,k+1}) && \forall i \in I,\ k \ne \ell
\end{aligned}
```

The constraints say, in order:

1. In each stage, one product comes after each product, and one before it.
2. One product is the last one in the cycle.
3. A product waits until the one before it is finished and the machine is clean. This doesn't hold after the last product.
4. After the last product, the next cycle starts.
5. Working and cleaning fill the whole cycle.
6. Each product starts in the cycle. Product A starts at 0 in the first stage.
7. Each stage makes what is sold in a cycle.
8. The stage is ahead the most when the next one starts, or when it ends itself.
9. It is behind the most when it starts, or when the next one ends.

A tank must be able to hold the surplus and the deficit together. The stock of a final product grows to $`x_i (H - d_{i\ell})`$ while the last stage makes it, and is then sold until nothing is left. So the average stock is half of this.

The model in MINLPLib has 230 variables for the first instance, and ours has 77. It is smaller mainly because it has no list of times for each machine. It also has no binary variables for the tanks, but this is a simplification: if a stage ends a product before the next one starts it, the tank is counted too large. It never has to hold more than a whole batch. This doesn't change the best solutions of these three instances, which reach the published values. It does matter for the small example EX1 in the source, so that example isn't included. The instances with two machines in a stage aren't included either.

## Run it

```bash
uv run python minlplib/periodic_scheduling/gamspy_model.py                     # multiplants_mtg2
uv run python minlplib/periodic_scheduling/gamspy_model.py multiplants_mtg6
```

All instances fit the demo license. The numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

SBB found these solutions. The model is not convex, so SBB can't prove that they are the best. MINLPLib lists upper bounds that are equal to the values of the first two, so these are the global optima. For the third one, its best upper bound is 5,314.47.

| Instance | Products | Stages | Variables | Constraints | Profit | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `multiplants_mtg2` | 4 | 2 | 77 | 100 | 7,099.186 | 7,099.186 [1] | Published |
| `multiplants_mtg5` | 3 | 3 | 76 | 102 | 5,924.649 | 5,924.649 [1] | Published |
| `multiplants_mtg6` | 4 | 3 | 113 | 158 | 5,314.431 | 5,314.431 [1] | Published |

In all three solutions, only product C is sold more than needed.

MINLPLib also has instances with the name `stg`. They are from a second model of the source, where all machines share one list of times, so their values are different.

## Source

- **Problem and data:** Castro and Novais [2]. The numbers are from their files `MTG_EX2.gms`, `MTG_EX5.gms` and `MTG_EX6.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.

References:

1. MINLPLib, instances [`multiplants_mtg2`](https://www.minlplib.org/multiplants_mtg2.html), [`multiplants_mtg5`](https://www.minlplib.org/multiplants_mtg5.html) and [`multiplants_mtg6`](https://www.minlplib.org/multiplants_mtg6.html).
2. P. M. Castro and A. Q. Novais, "Periodic Scheduling of Continuous Multiproduct Plants", [minlp.org, problem 34](https://www.minlp.org/library/problem/index.php?i=34) (2009).
