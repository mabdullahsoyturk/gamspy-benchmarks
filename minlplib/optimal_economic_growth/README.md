# Optimal economic growth

A country can consume its output now, or invest it to produce more later. Decide for each year how much to invest, so that the people get the highest utility over the whole horizon.

This is a classic problem of economics that goes back to Ramsey [3]. MINLPLib has two instances: `ramsey` [1] has 11 years, and `chakra` [2] has 20. They differ in the utility function and in what must be left at the end, and one model covers both.

## Formulation

**Sets**

- $`t \in \{0, 1, \dots, T\}`$: years, where year $`T`$ is only there for the capital at the end

**Parameters**

- $`\alpha_t`$: output of one unit of capital in year $`t`$ (`productivity` in the code), which grows with the labor force and technical progress
- $`\beta`$: exponent of capital in the production function (`capital_exponent`)
- $`\delta`$: part of the capital that is lost in a year (`depreciation`)
- $`K_0`$: capital at the start (`first_capital`)
- $`w_t`$: weight of year $`t`$ (`weight`)
- $`\underline{C}`$: least consumption (`least_consumption`)
- $`\underline{I}`$, $`\overline{I}_t`$: least and most investment (`least_investment` and `most_investment`)
- $`K_T`$: least capital at the end (`last_capital`)
- $`\gamma`$: least growth factor of the capital in the last step (`last_growth`)
- $`\eta`$: exponent in the utility (`utility_exponent`)

**Variables**

- $`k_t`$: capital at the start of year $`t`$ (`capital`)
- $`c_t`$: consumption in year $`t`$ (`consumption`)
- $`i_t`$: investment in year $`t`$ (`investment`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{t=0}^{T-1} w_t \, U(c_t) \\
\text{s.t.} \quad & c_t + i_t \le \alpha_t k_t^{\beta} && \forall t = 0, \dots, T - 1 \\
& k_{t+1} = (1 - \delta) k_t + i_t && \forall t = 0, \dots, T - 1 \\
& k_T \ge \gamma k_{T-1}, \quad k_T \ge K_T, \quad k_0 = K_0 \\
& c_t \ge \underline{C}, \quad \underline{I} \le i_t \le \overline{I}_t && \forall t = 0, \dots, T - 1
\end{aligned}
```

The utility grows more slowly the more people consume already:

| Instance | $`U(c)`$ | End of the horizon |
|---|---|---|
| `ramsey` | $`\ln c`$ | The capital must grow by 3% in the last step, like the labor force. The last year has a large weight, because it stands for all years after it. |
| `chakra` | $`c^{\eta} / \eta`$ with $`\eta = 0.1`$ | The capital must be enough for an output that has grown by 6% per year. |

Without a rule for the end, investing in the last year would bring no benefit: in `chakra`, the country would use up its capital, and in `ramsey`, it would only invest the minimum in that year. In `ramsey`, investment is also limited: it starts at 0.05 and its limit grows by 15% per year.

In `chakra`, the source has no limits for the investment, so the country can even consume capital. The code also keeps the capital above 0, where the slope of the production function is infinite.

The source has an equation for the output instead of the first constraint. The inequality keeps the model convex, and the best solution uses the whole output anyway.

The model is convex, so every local optimum is a global one.

## Run it

```bash
uv run python minlplib/optimal_economic_growth/gamspy_model.py          # ramsey
uv run python minlplib/optimal_economic_growth/gamspy_model.py chakra
```

Both fit the demo license. The source computes its data with formulas, so there is no `instances.csv`. The formulas are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for both.

| Instance | Variables | Constraints | Utility | Reference value | Type |
|---|---|---|---|---|---|
| `ramsey` | 34 | 23 | 2.48747 | 2.48747 [1] | Published |
| `chakra` | 61 | 41 | 179.134 | 179.134 [2] | Published |

MINLPLib minimizes the negative of the objective, so its values are negative.

In `ramsey`, consumption grows from 0.95 to 1.22, and the limit on investment holds the economy back in the first years. In `chakra`, the capital grows until year 17. After that, the country consumes more than it can without shrinking its capital, until only the required capital is left.

## Source

- **Problem:** Ramsey [3] and Chakravarty [4].
- **Data:** the models [`ramsey`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_ramsey.html) and [`chakra`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_chakra.html) in the GAMS Model Library, © GAMS Development Corporation. Their pages state no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`ramsey`](https://www.minlplib.org/ramsey.html).
2. MINLPLib, instance [`chakra`](https://www.minlplib.org/chakra.html).
3. F. P. Ramsey, "A Mathematical Theory of Saving", *Economic Journal* (1928).
4. S. Chakravarty, "Optimum Savings with a Finite Planning Horizon", *International Economic Review* 3 (1962), pages 338-355.
