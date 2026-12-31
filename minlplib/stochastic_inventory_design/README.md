# Supply chain design with stochastic inventory

A supplier sends goods to distribution centers, and each center sends them on to some shops (retailers). Nobody knows the demand of a day exactly. So a center also keeps a safety stock for the time until the next order arrives. Decide which centers to open and which shops each one serves, so that the total cost of a year is as low as possible.

One center for many shops needs less safety stock, because high and low demands balance each other. But then the ways to the shops are longer.

This is the instance `supplychain` of MINLPLib [1]. The source [2] also has results for other weights of the costs.

## Formulation

**Sets**

- $`i \in I`$: retailers
- $`j \in J`$: distribution centers

**Parameters**

- $`f_j`$: cost of an open center in a year (`opening_cost` in the code)
- $`F_j`$: cost of an order (`order_cost`)
- $`g_j, a_j`$: cost of the transport to the center, for an order and for each unit (`fixed_shipping` and `unit_shipping`)
- $`d_{ij}`$: cost of the transport to the retailer, for each unit (`distance_cost`)
- $`\mu_i, \sigma_i`$: mean and standard deviation of the demand on a day (`demand` and `deviation`)
- $`\chi`$: days in a year (`data.days`)
- $`L`$: days between an order and its arrival (`data.lead_time`)
- $`h`$: cost to keep a unit for a year (`data.holding_cost`)
- $`z = 1.96`$: size of the safety stock in standard deviations (`data.service`). With it, the stock is large enough for 97.5% of the orders.
- $`\beta, \theta`$: weights of the transport and of the inventory (`data.transport_weight` and `data.inventory_weight`)

**Variables**, all $`\ge 0`$

- $`x_j \in \{0, 1\}`$: 1 if the center is opened (`build`)
- $`y_{ij} \in \{0, 1\}`$: 1 if the center serves the retailer (`serve`)
- $`n_j`$: number of orders in a year (`orders`)
- $`s_j`$: average stock without the safety stock (`working_stock`)
- $`v_j`$: standard deviation of the demand until an order arrives (`spread`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{j \in J} (f_j x_j + F_j n_j) + \beta \sum_{j \in J} \left( g_j n_j + \sum_{i \in I} (a_j + d_{ij}) \chi \mu_i y_{ij} \right) + \theta h \sum_{j \in J} (s_j + z v_j) \\
\text{s.t.} \quad & \sum_{j \in J} y_{ij} = 1 && \forall i \in I \\
& y_{ij} \le x_j && \forall i \in I, j \in J \\
& n_j \ge x_j && \forall j \in J \\
& 2 n_j s_j \ge \sum_{i \in I} \chi \mu_i y_{ij}^2 && \forall j \in J \\
& v_j^2 \ge \sum_{i \in I} L \sigma_i^2 y_{ij}^2 && \forall j \in J
\end{aligned}
```

The constraints say, in order:

1. One center serves each retailer.
2. Only an open center can serve.
3. An open center orders at least once in a year.
4. The average stock is half of an order.
5. The demands of the retailers don't depend on each other, so their variances add up.

The variable $`y_{ij}`$ is 0 or 1, so its square is the same. With the squares, the last two constraints are convex (second-order cones). So CPLEX can prove that a solution is optimal. The formulations in the source are not convex.

## Run it

```bash
uv run python minlplib/stochastic_inventory_design/gamspy_model.py
```

The model fits the demo license. The numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

CPLEX proved that all these solutions are optimal. The model has 30 variables and 33 constraints.

| Weight of the transport | Weight of the inventory | Open centers | Cost | Reference value | Type |
|---|---|---|---|---|---|
| 0.01 (`supplychain`) | 0.01 | 2 | 2,260.26 | 2,260.26 [1, 2] | Published |
| 0.1 | 0.01 | 3 | 8,122.93 | 8,122.93 [2] | Published |
| 0.001 | 0.01 | 1 | 1,099.25 | 1,099.25 [2] | Published |
| 0.01 | 0.1 | 1 | 5,359.18 | 5,359.18 [2] | Published |
| 0.01 | 0.001 | 3 | 1,341.04 | 1,341.04 [2] | Published |

If the transport is more important, more centers are open. If the inventory is more important, fewer centers are open.

## Source

- **Problem and data:** You and Grossmann [2]. The numbers are from their file `Model_P2.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.
- **Two versions of the data:** the text of the source has the costs 13, 10 and 14 for the transport of an order. The files have 1.3, 1.0 and 1.4. Only the numbers in the files lead to the published costs, so we use them.

References:

1. MINLPLib, instance [`supplychain`](https://www.minlplib.org/supplychain.html).
2. F. You and I. E. Grossmann, "Mixed-Integer Nonlinear Programming Models and Algorithms for Large-Scale Supply Chain Design with Stochastic Inventory Management", [minlp.org, problem 30](https://www.minlp.org/library/problem/index.php?i=30) (2009).
