# General equilibrium model of Cameroon

The model describes the economy of Cameroon in 1979/80 with eleven sectors, from food crops to public services. Producers hire workers, buy goods from each other and sell at home or abroad. Households, the government and investors buy goods made at home and imports. Find the prices, wages and amounts at which everything that is made is also used, all workers have work, and everyone spends what they earn.

This is the problem of the instance `camcns` of MINLPLib [1]. The model is from a report by Condon, Dahl and Devarajan [2]. The [model of Korea](../korea_equilibrium/README.md) is similar, but smaller.

## Formulation

**Sets**

- $`i, j \in I`$: sectors. Each one makes one kind of goods.
- $`T \subset I`$: sectors with imports and exports (`traded` in the code). Construction and public services have none.
- $`k \in K`$: kinds of labor. $`K_i`$ are those that sector $`i`$ has (`works`).

**Parameters**

- $`a_{ij}`$: amount of good $`i`$ for one unit of output of sector $`j`$ (`inputs`)
- $`b_{ij}`$: amount of good $`i`$ in one unit of new capital of sector $`j`$ (`capital_goods`)
- $`t_i, \tau_i`$: tax on the output and on imports (`indirect_tax`, `tariff`)
- $`A_i, \kappa_i`$: productivity and capital of the sector (`productivity`, `capital`)
- $`d_i`$: part of the capital that is worn out in a year (`depreciation`)
- $`\alpha_{ik}`$: part of the value added that goes to labor $`k`$ (`labor_share`)
- $`r_{ik}`$: wage in the sector compared with the average of labor $`k`$ (`relative_wage`)
- $`L_k`$: number of workers (`workers`)
- $`\eta_i, \gamma_i, G_i`$: elasticity, weight and scale of the split between exports and home sales (`export_elasticity`, `export_weight`, `export_scale`), with $`\phi_i = 1 + 1 / \eta_i`$
- $`\sigma_i, \delta_i, D_i`$: elasticity, weight and scale of the mix of imports and home goods (`import_elasticity`, `import_weight`, `import_scale`), with $`\rho_i = 1 - 1 / \sigma_i`$
- $`\hat e_i, \epsilon_i`$: exports in the base year, and how strongly foreign buyers react to the price (`base_exports`, `foreign_elasticity`)
- $`\beta_i, v_i`$: shares of consumption and investment (`consumption_share`, `investment_share`)
- $`n_i`$: part of the output that is added to the inventory (`inventory_share`)
- $`C_i`$: amount that the government pays, which is 0 except for public services (`public_consumption`)
- $`z`$: part of the income that is saved (`saving_rate`)
- $`f`$: money that flows in from abroad (`foreign_saving`)

**Variables**, all at least 0.001

- $`p_i`$: price at home, for home goods and imports together (`price`)
- $`p^H_i`$: price of goods that are made and sold at home (`home_price`)
- $`p^E_i`$: price of exports (`export_price`)
- $`p^Q_i`$: average price of the output (`output_price`)
- $`p^N_i`$: what is left of it after tax and inputs (`net_price`)
- $`p^K_i`$: price of one unit of new capital (`capital_price`)
- $`q_i, h_i, e_i, m_i, s_i`$: output, home sales, exports, imports and supply (`output`, `home_sales`, `exports`, `imports`, `supply`), where $`e_i = m_i = 0`$ for $`i \notin T`$
- $`l_{ik}`$: workers of kind $`k`$ in the sector (`employment`)
- $`w_k`$: average wage (`wage`)
- $`c_i`$: goods that the households buy (`consumption`), only for goods with $`\beta_i > 0`$
- $`F`$: money that is invested (`investment`)

The price of imports at home is always 1, with the tariff. The part $`\tau_i / (1 + \tau_i)`$ of it is the tariff. Worn out capital costs $`W = \sum_{i \in I} d_i p^K_i \kappa_i`$, and the income of the households is $`Y = \sum_{i \in I} p^N_i q_i - W`$.

**Model**

Prices:

```math
\begin{aligned}
p_i s_i &= p^H_i h_i + m_i && \forall i \in I & (1) \\
p^Q_i q_i &= p^H_i h_i + p^E_i e_i && \forall i \in I & (2) \\
p^N_i &= (1 - t_i) p^Q_i - \sum_{j \in I} a_{ji} p_j && \forall i \in I & (3) \\
p^K_i &= \sum_{j \in I} b_{ji} p_j && \forall i \in I & (4)
\end{aligned}
```

Production and labor:

```math
\begin{aligned}
q_i &= A_i \kappa_i^{1 - \sum_{k \in K} \alpha_{ik}} \prod_{k \in K_i} l_{ik}^{\alpha_{ik}} && \forall i \in I & (5) \\
r_{ik} w_k l_{ik} &= \alpha_{ik} p^N_i q_i && \forall i \in I, k \in K_i & (6) \\
\sum_{i : k \in K_i} l_{ik} &= L_k && \forall k \in K & (7)
\end{aligned}
```

Trade:

```math
\begin{aligned}
q_i &= G_i \left( \gamma_i e_i^{\phi_i} + (1 - \gamma_i) h_i^{\phi_i} \right)^{1 / \phi_i} && \forall i \in T & (8) \\
e_i &= h_i \left( \frac{p^E_i}{p^H_i} \cdot \frac{1 - \gamma_i}{\gamma_i} \right)^{\eta_i} && \forall i \in T & (9) \\
s_i &= D_i \left( \delta_i m_i^{\rho_i} + (1 - \delta_i) h_i^{\rho_i} \right)^{1 / \rho_i} && \forall i \in T & (10) \\
m_i &= h_i \left( p^H_i \cdot \frac{\delta_i}{1 - \delta_i} \right)^{\sigma_i} && \forall i \in T & (11) \\
q_i &= h_i && \forall i \in I \setminus T & (12) \\
s_i &= h_i && \forall i \in I \setminus T & (13) \\
e_i &= \frac{\hat e_i}{(p^E_i)^{\epsilon_i}} && \forall i \in T & (14)
\end{aligned}
```

Savings and demand:

```math
\begin{aligned}
F &= z Y + \sum_{i \in I} t_i p^Q_i q_i + \sum_{i \in T} \frac{\tau_i}{1 + \tau_i} m_i - \sum_{i \in I} p_i C_i + W + f && & (15) \\
p_i c_i &= \beta_i (1 - z) Y && \forall i \in I : \beta_i > 0 & (16) \\
s_i &= \sum_{j \in I} a_{ij} q_j + c_i + C_i + n_i q_i + \sum_{j \in I} b_{ij} \frac{v_j}{p^K_j} \left( F - \sum_{l \in I} n_l p_l q_l \right) && \forall i \in I & (17)
\end{aligned}
```

The model has no objective. It is a system with as many equations as variables.

1. The value of the goods at home is the value of home goods and imports.
2. The value of the output is the value of home sales and exports.
3. The net price is what remains for workers and owners after the tax and the inputs.
4. New capital costs as much as the goods in it.
5. Workers and capital make the output.
6. Each kind of labor gets its share of the value added. This is the number of workers with the largest profit.
7. All workers have work.
8. A sector can't switch freely between goods for home and for abroad.
9. This split gives the producers the largest income.
10. Imports and home goods can only partly replace each other.
11. This mix is the cheapest one for the buyers.
12. Sectors without exports sell everything at home.
13. Without imports, only home goods are on the market.
14. Foreign buyers take less if the price rises.
15. The invested money is what households and the government save, the money for worn out capital, and the money from abroad. The government saves its taxes minus what it pays for public services.
16. The households spend fixed shares of what is left after savings.
17. All goods are used: as inputs, by households, by the government, for the inventory or as new capital. The money that isn't needed for the inventory is spent on new capital.

Imports are also paid by exports and money from abroad. This follows from the other equations, so the model has no equation for it. The test checks it.

**Fitting the parameters**

The source gives the values of the base year. The function `calibrate` in [data_loader.py](data_loader.py) computes $`A_i`$, $`\alpha_{ik}`$, $`\gamma_i`$, $`G_i`$, $`\delta_i`$ and $`D_i`$ from them, so that the producers and buyers would have made the choices of the base year if all prices were 1.

**Difference from the source**

The source has more variables and equations, for taxes, savings and other sums that are left out or combined here. It also has a tax on exports, but the rate is 0. The equilibrium is the same.

## Run it

```bash
uv run python minlplib/cameroon_equilibrium/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in the folder [data](data) and in [data_loader.py](data_loader.py).

## Results

PATH, GAMSPy's default solver for this model, solved the system.

| Instance | Variables | Constraints | Consumption index | Reference value | Type |
|---|---|---|---|---|---|
| `camcns` | 158 | 158 | 191.7346 | 191.7346 | Published |

MINLPLib gives the value 0 for this instance, which only shows that the system has a solution. The reference value here is from the solution that MINLPLib publishes. It is the last number in the file, the consumption index $`\prod_{i \in I} c_i^{\beta_i}`$.

The equilibrium should also give back the base year, because the parameters were fitted to it. The solver starts from round numbers and gets there: all prices of the goods at home (`price`) are between 0.9999 and 1.0002, and the output of each sector differs by at most 0.021% from the base year.

## Source

- **Problem:** Condon, Dahl and Devarajan [2]. We had no access to the report, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`camcns`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_camcns.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`camcns`](https://www.minlplib.org/camcns.html).
2. T. Condon, H. Dahl and S. Devarajan, *Implementing a Computable General Equilibrium Model on GAMS: The Cameroon Model*, The World Bank (1987).
