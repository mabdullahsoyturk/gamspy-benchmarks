# Market equilibrium with activity analysis

A small economy makes food and goods of heavy and light industry from labor and capital. Each good can be made with three technologies. Workers and entrepreneurs own the labor and capital, and spend their income on food and light industry goods. Find prices at which all markets clear: nothing is missing, and nobody can make a profit by producing more.

This is the problem of the instance `prolog` of MINLPLib [1]. It is from a paper by Norton and Scandizzo [2].

## Formulation

**Sets**

- $`i, j \in I`$: goods
- $`h \in H`$: households
- $`k \in K`$: resources, which are labor and capital
- $`t \in T`$: technologies

**Parameters**

- $`a_{ij}`$: amount of good $`i`$ for one unit of good $`j`$ (`inputs` in the code)
- $`b_{itk}`$: amount of resource $`k`$ for one unit of good $`i`$ with technology $`t`$ (`resource_needs`)
- $`e_k`$: amount of the resource (`endowment`)
- $`\theta_{hk}`$: part of the resource that household $`h`$ owns (`ownership`)
- $`\gamma_{ih}`$: amount of good $`i`$ that household $`h`$ buys first (`basic_need`)
- $`\beta_{ih}`$: part of the remaining income that it spends on good $`i`$ (`share`), where $`\sum_{i \in I} \beta_{ih} = 1`$

**Variables**, all nonnegative

- $`p_i`$: price of the good (`price`). In the code it is at least 0.01, because the demand isn't defined at 0. The prices in the equilibrium are far above this limit.
- $`w_k`$: price of the resource, such as the wage (`wage`)
- $`q_{it}`$: amount of good $`i`$ made with technology $`t`$ (`make`)

The income of a household is $`y_h = \sum_{k \in K} \theta_{hk} e_k w_k`$. It first buys its basic needs and then divides the rest of its income:

```math
x_{ih} = \gamma_{ih} + \frac{\beta_{ih}}{p_i} \left( y_h - \sum_{j \in I} \gamma_{jh} p_j \right)
```

**Model**

```math
\begin{aligned}
\sum_{t \in T} q_{it} \ge \sum_{j \in I} \sum_{t \in T} a_{ij} q_{jt} + \sum_{h \in H} x_{ih} \quad & \perp \quad p_i \ge 0 && \forall i \in I \\
e_k \ge \sum_{i \in I} \sum_{t \in T} b_{itk} q_{it} \quad & \perp \quad w_k \ge 0 && \forall k \in K \\
\sum_{j \in I} a_{ji} p_j + \sum_{k \in K} b_{itk} w_k \ge p_i \quad & \perp \quad q_{it} \ge 0 && \forall i \in I, t \in T
\end{aligned}
```

The model has no objective. The sign $`\perp`$ means that either the constraint holds with equality or the variable is 0:

1. Enough of each good is made. A good that is left over has a price of 0.
2. The resources are not exceeded. A resource that is left over has a price of 0.
3. No technology makes a profit. A technology that would make a loss isn't used.

Such a model is called a mixed complementarity problem. Only the ratios of the prices matter, so the code fixes the price of food at its old value. The food market is then not part of the model, but it clears anyway if all other markets do. The test checks this.

**Fitting the demand**

The source gives the old prices and consumption, how the demand reacts to income, and a number for the value of money. The function `fit_demand` computes $`\gamma_{ih}`$ and $`\beta_{ih}`$ from them, so that the households buy the old amounts at the old prices and incomes.

**Difference from the source**

The source maximizes the spending minus the income of all households, with inequalities instead of the complementarity conditions. The source has three demand functions, and this model uses the second one, the linear expenditure system. With it, the best value is 0 and is reached only in an equilibrium. MINLPLib has the first one, a linear function, with which the demand only fits the income near the old prices. There, the value can also be 0 when households buy less than they demand, as in the published solution.

## Run it

```bash
uv run python minlplib/market_equilibrium/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

PATH, GAMSPy's default solver for this model, found an equilibrium.

| Instance | Variables | Constraints | Spending minus income | Reference value | Type |
|---|---|---|---|---|---|
| `prolog` | 14 | 14 | 0 | 0 | Computed |

The reference needs no source, because 0 is what defines an equilibrium. MINLPLib has the same value for its version. The value alone says little, so the test also checks that every market clears and that no technology makes a profit.

| | Old price | Equilibrium |
|---|---|---|
| Food | 0.5942 | 0.5942 (fixed) |
| Heavy industry | 1.6167 | 1.6158 |
| Light industry | 1.3108 | 1.3044 |

Labor and capital have the same price, 0.1308. In the solution that PATH found, food and heavy industry use the third technology, and light industry uses the second and third one. Other equilibria have the same prices but different technologies: since the wages are equal, all three technologies for food cost the same.

## Source

- **Problem:** Norton and Scandizzo [2]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`prolog`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_prolog.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`prolog`](https://www.minlplib.org/prolog.html).
2. R. D. Norton and P. L. Scandizzo, "Market Equilibrium Computations in Activity Analysis Models", *Operations Research* 29, 2 (1981), pages 243-262.
