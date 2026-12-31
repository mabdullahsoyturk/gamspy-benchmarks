# General equilibrium model of Korea

The model describes the economy of Korea in 1963 with three sectors: agriculture, industry and services. Producers hire workers, buy goods from each other and sell at home or abroad. Households, the government and investors buy goods made at home and imports. Find the prices, wages and amounts at which everything that is made is also used, all workers have work, and everyone spends what they earn.

This is the problem of the instance `korcns` of MINLPLib [1]. The model is from a book chapter by Lewis and Robinson [2].

## Formulation

**Sets**

- $`i, j \in I`$: sectors. Each one makes one kind of goods.
- $`k \in K`$: kinds of labor. $`K_i`$ are those that sector $`i`$ has (`works` in the code).

**Parameters**

- $`a_{ij}`$: amount of good $`i`$ for one unit of output of sector $`j`$ (`inputs`)
- $`b_{ij}`$: amount of good $`i`$ in one unit of new capital of sector $`j`$ (`capital_goods`)
- $`t_i, \tau_i`$: tax on the output and on imports (`indirect_tax`, `tariff`)
- $`\hat p^M_i, \hat p^E_i`$: prices of imports and exports on the world market (`world_import_price`, `world_export_price`)
- $`\omega_i`$: weight of the good in the price index (`index_weight`)
- $`A_i, \kappa_i`$: productivity and capital of the sector (`productivity`, `capital`)
- $`\alpha_{ik}`$: part of the value added that goes to labor $`k`$ (`labor_share`)
- $`r_{ik}`$: wage in the sector compared with the average of labor $`k`$ (`relative_wage`)
- $`L_k`$: number of workers (`workers`)
- $`\eta_i, \gamma_i, G_i`$: elasticity, weight and scale of the split between exports and home sales (`export_elasticity`, `export_weight`, `export_scale`), with $`\phi_i = 1 + 1 / \eta_i`$
- $`\sigma_i, \delta_i, D_i`$: elasticity, weight and scale of the mix of imports and home goods (`import_elasticity`, `import_weight`, `import_scale`), with $`\rho_i = 1 - 1 / \sigma_i`$
- $`\beta_i, g_i, v_i`$: shares of consumption, government demand and investment (`consumption_share`, `government_share`, `investment_share`)
- $`C`$: amount that the government uses (`government_consumption`)
- $`z, t^Y`$: parts of the income that are saved and paid as tax (`saving_rate`, `income_tax`)
- $`f, f'`$: foreign money that is saved, and foreign loans that are income (`foreign_saving`, `foreign_loans`)

**Variables**, all at least 0.001 except $`\pi`$, which can be negative

- $`p_i`$: price at home, for home goods and imports together (`price`)
- $`p^H_i`$: price of goods that are made and sold at home (`home_price`)
- $`p^Q_i`$: average price of the output (`output_price`)
- $`p^N_i`$: what is left of it after tax and inputs (`net_price`)
- $`p^K_i`$: price of one unit of new capital (`capital_price`)
- $`q_i, h_i, e_i, m_i, s_i`$: output, home sales, exports, imports and supply (`output`, `home_sales`, `exports`, `imports`, `supply`)
- $`l_{ik}`$: workers of kind $`k`$ in the sector (`employment`)
- $`w_k`$: average wage (`wage`)
- $`c_i`$: goods that the households buy (`consumption`)
- $`F`$: money that is invested (`investment`)
- $`\pi`$: extra price of imports because foreign money is scarce (`premium`)

Imports cost $`p^M_i = \hat p^M_i (1 + \tau_i + \pi)`$ at home. The income of the households is $`Y = \sum_{i \in I} p^N_i q_i + f' + \pi \sum_{i \in I} \hat p^M_i m_i`$.

**Model**

Prices:

```math
\begin{aligned}
p_i s_i &= p^H_i h_i + p^M_i m_i && \forall i \in I & (1) \\
p^Q_i q_i &= p^H_i h_i + \hat p^E_i e_i && \forall i \in I & (2) \\
p^N_i &= (1 - t_i) p^Q_i - \sum_{j \in I} a_{ji} p_j && \forall i \in I & (3) \\
p^K_i &= \sum_{j \in I} b_{ji} p_j && \forall i \in I & (4) \\
\sum_{i \in I} \omega_i p_i &= 1 && & (5)
\end{aligned}
```

Production and labor:

```math
\begin{aligned}
q_i &= A_i \kappa_i^{1 - \sum_{k \in K} \alpha_{ik}} \prod_{k \in K_i} l_{ik}^{\alpha_{ik}} && \forall i \in I & (6) \\
r_{ik} w_k l_{ik} &= \alpha_{ik} p^N_i q_i && \forall i \in I, k \in K_i & (7) \\
\sum_{i : k \in K_i} l_{ik} &= L_k && \forall k \in K & (8)
\end{aligned}
```

Trade:

```math
\begin{aligned}
q_i &= G_i \left( \gamma_i e_i^{\phi_i} + (1 - \gamma_i) h_i^{\phi_i} \right)^{1 / \phi_i} && \forall i \in I & (9) \\
e_i &= h_i \left( \frac{\hat p^E_i}{p^H_i} \cdot \frac{1 - \gamma_i}{\gamma_i} \right)^{\eta_i} && \forall i \in I & (10) \\
s_i &= D_i \left( \delta_i m_i^{\rho_i} + (1 - \delta_i) h_i^{\rho_i} \right)^{1 / \rho_i} && \forall i \in I & (11) \\
m_i &= h_i \left( \frac{p^H_i}{p^M_i} \cdot \frac{\delta_i}{1 - \delta_i} \right)^{\sigma_i} && \forall i \in I & (12) \\
\sum_{i \in I} \hat p^M_i m_i &= \sum_{i \in I} \hat p^E_i e_i + f + f' && & (13)
\end{aligned}
```

Demand:

```math
\begin{aligned}
p_i c_i &= \beta_i (1 - z) (1 - t^Y) Y && \forall i \in I & (14) \\
s_i &= \sum_{j \in I} a_{ij} q_j + c_i + g_i C + \sum_{j \in I} b_{ij} \frac{v_j F}{p^K_j} && \forall i \in I & (15)
\end{aligned}
```

The model has no objective. It is a system with as many equations as variables.

1. The value of the goods at home is the value of home goods and imports.
2. The value of the output is the value of home sales and exports.
3. The net price is what remains for workers and owners after the tax and the inputs.
4. New capital costs as much as the goods in it.
5. The average price stays at 1. Only the ratios of the prices matter, so one equation has to fix their level.
6. Workers and capital make the output.
7. Each kind of labor gets its share of the value added. This is the number of workers with the largest profit.
8. All workers have work.
9. A sector can't switch freely between goods for home and for abroad.
10. This split gives the producers the largest income.
11. Imports and home goods can only partly replace each other.
12. This mix is the cheapest one for the buyers.
13. Imports are paid by exports and foreign money.
14. The households spend fixed shares of what is left after tax and savings.
15. All goods are used: as inputs, by households, by the government or as new capital.

All savings are also invested. This follows from the other equations, so the model has no equation for it. The test checks it.

**Difference from the source**

The source has more variables and equations. It has two types of households, for workers and for owners of capital. Both have the same saving rate, income tax and shares of consumption, so they are one household here. Taxes, savings and other sums that aren't needed for the equations are left out. The equilibrium is the same.

## Run it

```bash
uv run python minlplib/korea_equilibrium/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

PATH, GAMSPy's default solver for this model, solved the system.

| Instance | Variables | Constraints | Consumption index | Reference value | Type |
|---|---|---|---|---|---|
| `korcns` | 43 | 43 | 339.2130 | 339.2130 | Published |

MINLPLib gives the value 0 for this instance, which only shows that the system has a solution. The reference value here is from the solution that MINLPLib publishes. It is the last number in the file, the consumption index $`\prod_{i \in I} c_i^{\beta_i}`$.

The source also gives the values of 1963. The equilibrium is close to them:

| | Agriculture | Industry | Services |
|---|---|---|---|
| Output in 1963 | 657.37 | 840.05 | 515.43 |
| Output in the model | 657.79 | 837.14 | 515.59 |
| Exports in 1963 | 15.66 | 27.83 | 23.40 |
| Exports in the model | 15.20 | 26.97 | 22.51 |
| Imports in 1963 | 69.94 | 118.13 | 5.41 |
| Imports in the model | 69.11 | 116.92 | 4.90 |

The amounts are in billions of won at the prices of 1968.

## Source

- **Problem:** Lewis and Robinson [2]. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`korcns`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_korcns.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`korcns`](https://www.minlplib.org/korcns.html).
2. J. Lewis and S. Robinson, "Chapter 11", in H. B. Chenery, S. Robinson and M. Syrquin (eds.), *Industrialization and Growth: A Comparative Study*, Oxford University Press (1986).
