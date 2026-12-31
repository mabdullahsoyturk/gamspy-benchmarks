# Substitution and structural change

A developing economy has four sectors: light industry, food, heavy industry and services. Decide how much each sector produces and trades with other countries, and which prices follow, so that people can consume as much as possible with the labor and capital that the economy has.

This is the instance `chenery` of MINLPLib [1]. The model is by Chenery and Raduchel [2], who used it to study how much depends on the ability to replace labor with capital.

## Formulation

**Sets**

- $`i, j \in I`$: sectors, each of which makes one good
- $`T \subset I`$: goods that can be traded (all but services)

**Parameters**

- $`a_{ij}`$: units of good $`i`$ used to make a unit of good $`j`$ (`inputs` in the code)
- $`d_i`$: consumption of good $`i`$ in the base year (`base_demand`)
- $`\theta_i`$: price elasticity, the change of demand in percent when the price rises by 1% (`elasticity`)
- $`\sigma_i`$: elasticity of substitution, which says how easily capital replaces labor (`substitution`), and $`\rho_i = 1/\sigma_i - 1`$ (`exponent`)
- $`\delta_i`$, $`\gamma_i`$: weight of capital, and efficiency, in the production of good $`i`$ (`weight` and `efficiency`)
- $`\mu_i`$, $`\xi_i`$: cost of the first import of good $`i`$, and its increase for each further one (`import_cost` and `import_slope`)
- $`\nu_i`$, $`\alpha_i`$: revenue of the first export of good $`i`$, and its decrease for each further one (`export_revenue` and `export_slope`)
- $`\bar{L}`$, $`\bar{K}`$: labor and capital in the economy (`labor` and `capital` in the data)
- $`B = 0`$: most foreign money that imports can cost more than exports earn (`trade_deficit`)
- $`\bar{r} = 4`$: highest price of capital (`capital_price_limit`)

**Variables**

- $`x_i`$, $`y_i`$: output and consumption of good $`i`$ (`output` and `consumption`)
- $`e_i`$, $`m_i`$: exports and imports of good $`i \in T`$ (`exports` and `imports`)
- $`p_i`$: price of good $`i`$ (`price`)
- $`l_i`$, $`k_i`$: labor and capital used for a unit of good $`i`$ (`labor` and `capital`)
- $`r`$: price of capital, when a unit of labor costs 1 (`capital_price`)
- $`s`$: factor that converts prices to those of the base year (`price_scale`)

**Model**

With $`q_i = \left( \frac{\delta_i}{(1 - \delta_i) \, r} \right)^{\sigma_i}`$ (`capital_per_labor` in the code), and without the trade terms for services:

```math
\begin{aligned}
\max \quad & \sum_{i \in I} y_i \\
\text{s.t.} \quad & x_i + m_i \ge y_i + \sum_{j \in I} a_{ij} x_j + e_i && \forall i \in I \\
& y_i = d_i (s \, p_i)^{\theta_i} && \forall i \in I \\
& \sum_{i \in T} (\mu_i + \xi_i m_i) \, m_i \le \sum_{i \in T} (\nu_i - \alpha_i e_i) \, e_i + B \\
& \sum_{i \in I} l_i x_i \le \bar{L}, \quad \sum_{i \in I} k_i x_i = \bar{K} \\
& k_i = q_i l_i && \forall i \in I \\
& \gamma_i l_i = \left( \delta_i q_i^{-\rho_i} + 1 - \delta_i \right)^{1 / \rho_i} && \forall i \in I \\
& p_i = \sum_{j \in I} a_{ji} p_j + r k_i + l_i && \forall i \in I \\
& r \le \bar{r}, \quad \text{all variables} \ge 0
\end{aligned}
```

The constraints say, in order:

1. Goods are consumed, used up by other sectors or exported.
2. People consume less of a good when it is expensive.
3. Exports pay for the imports. The more a country buys or sells, the worse the terms are.
4. There is enough labor, and all capital is used.
5. Each sector uses the mix of capital and labor that costs the least.
6. This amount of labor and capital makes one unit of the good. The production function has a constant elasticity of substitution: $`\gamma \left( \delta k^{-\rho} + (1 - \delta) l^{-\rho} \right)^{-1/\rho} = 1`$.
7. The price of a good is what it costs to make it.

The model is nonconvex, and the solver looks for a local optimum. The code also keeps the prices away from 0, where the powers are not defined. The source has more limits, such as at most 400 for each import. We leave them out, because none of them matters in the solution.

## Run it

```bash
uv run python minlplib/structural_change/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py). The source has several sets of elasticities, and MINLPLib uses the one called `medium.a`.

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Total consumption | Reference value | Type |
|---|---|---|---|---|---|
| `chenery` | 28 | 23 | 1,058.92 | 1,058.92 [1] | Published |

MINLPLib minimizes the negative of the objective, so its value is -1,058.92.

The economy mainly exports food and imports products of heavy industry. The price of capital is at its limit of 4, so the limit decides the result. Without it, the solver finds a total consumption of 1,091.89 at a price of 21.9.

## Source

- **Problem:** Chenery and Raduchel [2]. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`chenery`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_chenery.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here.

References:

1. MINLPLib, instance [`chenery`](https://www.minlplib.org/chenery.html).
2. H. B. Chenery and W. J. Raduchel, "Substitution and Structural Change", in H. B. Chenery (ed.), *Structural Change and Development Policy*, Oxford University Press, New York and Oxford (1979). MINLPLib gives 1981 as the year.
