# Cycle stock with few replenishments

A shop sells 48 items. It orders each item at regular intervals and sells it until the next order arrives. Frequent orders keep the stock low, but the shop can only handle 100 orders a year. Decide how often to order each item so that the average stock has the lowest value.

This is the instance `stockcycle` of MINLPLib [1]. The problem is from a paper by Silver and Moon [2].

## Formulation

**Sets**

- $`i \in I`$: items
- $`n \in N`$: possible numbers of orders in three years, from 3 (once a year) to 156 (once a week)

**Parameters**

- $`d_i`$: value of the demand in a year (`demand` in the code)
- $`T = 3`$: length of the time in years (`years`)
- $`R`$: most orders of all items in a year (`orders_per_year`)

**Variables**

- $`x_{in} \in \{0, 1\}`$: 1 if item $`i`$ is ordered $`n`$ times (`choose`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} \sum_{n \in N} \frac{T d_i}{2 n} x_{in} \\
\text{s.t.} \quad & \sum_{n \in N} x_{in} = 1 && \forall i \in I \\
& \sum_{i \in I} \sum_{n \in N} n \, x_{in} \le T R
\end{aligned}
```

One order has a value of $`T d_i / n`$. The stock falls evenly from a full order to nothing, so its average value is half of that. The first constraint chooses one number of orders for each item, and the second one limits the orders of all items.

The number of orders is in the denominator, but because only a few numbers are possible, the model is linear.

## Run it

```bash
uv run python minlplib/cycle_stock/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CPLEX proved that the solution is optimal.

| Instance | Variables | Constraints | Average value of the stock | Reference value | Type |
|---|---|---|---|---|---|
| `stockcycle` | 432 | 49 | 119,948.69 | 119,948.69 [1] | Published |

The solution uses all 300 orders. The 27 cheapest items are ordered only once a year, and the six most valuable ones every two months.

## Source

- **Problem:** Silver and Moon [2]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`stockcc`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_stockcc.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`stockcycle`](https://www.minlplib.org/stockcycle.html).
2. E. A. Silver and I. Moon, "A Fast Heuristic for Minimizing Total Average Cycle Stock Subject to Practical Constraints", *Journal of the Operational Research Society* 50 (1999), pages 789-796.
