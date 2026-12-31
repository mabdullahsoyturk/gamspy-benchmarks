# Procurement contract selection

A company buys raw materials, turns them into products in several processes, and sells them. It can buy a material on the market, where the price is uncertain, or sign a contract with a fixed price. It also decides how much to sell: the more it sells, the lower the price must be. Find the plan with the largest expected profit.

These are the instances `procurement2mot`, `procurement1mot` and `procurement1large` of MINLPLib [1].

## Formulation

**Sets**

- $`c \in C`$: chemicals. Raw materials are $`R`$ and products are $`S`$ (`raw` and `sold` in the code).
- $`p \in P`$: processes
- $`t \in T`$: periods
- $`s \in \Omega`$: scenarios, which are equally likely
- $`n \in \{1, 2, 3\}`$: periods of a contract

**Parameters**

- $`a_{pc}`$: amount of the chemical that a process uses, or makes if it is negative (`amount`)
- $`K_p, o_{pt}`$: capacity and operating cost of a process (`capacity` and `operating_cost`)
- $`\pi_{cts}`$: price on the market (`spot_price`)
- $`\varepsilon_{cs}`$: real selling price minus the expected one (`price_error`)
- $`U_{ct}`$: most that can be bought (`supply`)
- $`L_c`$: most that can be stored (`stock_limit`)
- $`M_c`$: most that a contract can have for each period, which is the smallest capacity of a process with this material (`most`). For the discount, this is the most after the first 20.

**Variables** (the main ones)

- $`x_{pts} \ge 0`$: how much a process runs (`run`)
- $`v_{cts} \ge 0`$: stock at the end of the period. Nothing is stored in the first period (`stock`).
- $`m_{cts} \ge 0`$: amount bought on the market (`market`)
- $`k_{ct} \ge 0`$: amount bought with contracts, and $`\kappa_{ct}`$ is its cost
- $`q_{ct} \ge 0.1`$: sales (`sales`)

The sales and the contracts are the same in all scenarios. Only the market, the processes and the stocks can react.

**Model**

```math
\begin{aligned}
\max \quad & \sum_{c \in S} \sum_{t \in T} \Big( f_c(q_{ct}) + \frac{1}{|\Omega|} \sum_{s \in \Omega} \varepsilon_{cs} q_{ct} \Big) - \sum_{c \in R} \sum_{t \in T} \kappa_{ct} \\
& - \frac{1}{|\Omega|} \sum_{t \in T} \sum_{s \in \Omega} \Big( \sum_{c \in R} \pi_{cts} m_{cts} + \sum_{p \in P} o_{pt} x_{pts} + 0.03 \sum_{c \in C} v_{cts} \Big) \\
\text{s.t.} \quad & v_{c,t-1,s} + m_{cts} + k_{ct} = v_{cts} + \sum_{p \in P} a_{pc} x_{pts} + q_{ct} && \forall c \in C,\ t \in T,\ s \in \Omega \\
& m_{cts} + k_{ct} \le U_{ct} && \forall c \in R,\ t \in T,\ s \in \Omega \\
& x_{pts} \le K_p, \quad v_{cts} \le L_c
\end{aligned}
```

In the first constraint, only raw materials are bought and only products are sold.

**Contracts.** For each material and period, at most one of these contracts can be signed:

| Contract | Price | Amount |
|---|---|---|
| Discount | 1.85 for the first 20, and 1.45 for the rest | |
| Bulk | 1.80 for all, or 1.40 for all if the amount is large enough | at least 40 for the lower price |
| Fixed duration of 1, 2 or 3 periods | 2.00, 1.20 or 1.00 | at least 5, 25 or 30 for each period |

In the source, a contract for $`n`$ periods delivers everything in its last period, and no other contract with a fixed duration can end during it. In the small instances, all prices are multiplied by 1.7. In the large one, the prices and the amounts for material 10 are halved. The code has a binary variable for each choice.

**Income.** There are two curves for the income $`f_c(q)`$ from the sales $`q`$:

```math
f_c(q) = \beta_c\, q^{1 - 1 / E_c} \qquad \text{or} \qquad f_c(q) = \frac{q}{\mu_c} \left( \ln \frac{N_c - q}{q} - \sigma_c \right)
```

The first one has the elasticity $`E_c > 1`$ (`elasticity`), and the second one is called logit. $`N_c`$ is the size of the market, and the sales can be at most $`0.99 N_c`$. The instance `procurement2mot` has the first curve, and the two others have the second one.

The slope of both curves always falls, so a tangent is never below the curve. The code uses this:

1. Replace each curve by 12 tangents. This makes the model linear, and its profit is an upper bound.
2. Solve it with CPLEX.
3. Add a tangent to each curve at the new sales, and repeat this until the tangents fit to the curves.

In the end, the profit of the solution and the upper bound are nearly the same. So this proves that the solution is optimal.

## Run it

```bash
uv run python minlplib/contract_selection/gamspy_model.py                       # procurement2mot
uv run python minlplib/contract_selection/gamspy_model.py procurement1large
```

The first two instances fit the demo license. The numbers are in the folder [data](data), so there is no `instances.csv`.

## Results

All three solutions are proven to be optimal. The profit and the upper bound differ by less than 0.0001 in the small instances and by less than 0.001 in the large one.

| Instance | Processes | Variables | Constraints | Profit | Reference value | Type |
|---|---|---|---|---|---|---|
| `procurement2mot` | 3 | 582 | 656 | 212.0707 | 212.0707 [1] | Published |
| `procurement1mot` | 3 | 582 | 704 | 291.5417 | 291.5417 [1] | Published |
| `procurement1large` | 38 | 3,676 | 3,820 | 3,802.180 | 3,802.180 [1] | Published |

The constraints include all tangents. For `procurement1large`, the best upper bound in MINLPLib is 3,830.65. Our bound of 3,802.180 shows that the published solution is already the best one.

## Source

- **Problem and data:** Calfa and Grossmann [2]. The numbers are from their files `MotivatingExampleModelv1.gms` and `LargeExampleModelv1.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.
- **Contracts:** they are from Park, Park, Mele and Grossmann [3]. We had no access to this paper.

References:

1. MINLPLib, instances [`procurement2mot`](https://www.minlplib.org/procurement2mot.html), [`procurement1mot`](https://www.minlplib.org/procurement1mot.html) and [`procurement1large`](https://www.minlplib.org/procurement1large.html).
2. B. A. Calfa and I. E. Grossmann, "Optimal Procurement Contract Selection with Price Optimization under Uncertainty for Process Networks", [minlp.org, problem 196](https://www.minlp.org/library/problem/index.php?i=196) (2015).
3. M. Park, S. Park, F. D. Mele and I. E. Grossmann, "Modeling of Purchase and Sales Contracts in Supply Chain Optimization", *Industrial & Engineering Chemistry Research* 45, 14 (2006), pages 5013-5026.
