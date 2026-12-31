# General equilibrium model of India

The model describes the economy of India in 1973/74 with six sectors: agriculture, consumer goods, capital goods, intermediate goods, infrastructure and services. People live in a rural and an urban region. They work for a wage or for themselves, and buy what they need. Find the prices, incomes and amounts at which everything that is made is also used, and imports are paid by exports and money from abroad.

This is the problem of the instance `gancns` of MINLPLib [1]. The model is from a report by Mitra and Tendulkar [2].

## Formulation

**Sets**

- $`i, j \in I`$: sectors. Each one makes one kind of goods.
- $`r \in R`$: regions, which are urban and rural. Agriculture $`A`$ is rural, and all other sectors are urban. $`r_i`$ is the region of sector $`i`$ (`located` in the code).
- $`n \in N`$: stages of the production

**Production in stages**

Each stage combines two inputs that can partly replace each other. It has an amount $`x^n_i`$ and a price $`p^n_i`$ (`amount` and `price`):

| Stage | First input | Second input |
|---|---|---|
| `ownership` | capital and land | self-employed people |
| `value_added` | `ownership` | people with a wage |
| `inputs` | home inputs | imported inputs |
| `product` | `value_added` | `inputs` |
| `output` | `product` | infrastructure |
| `supply` | `output` | imports of capital goods |

For a stage with the inputs $`a_i`$ and $`b_i`$ at the prices $`p^a_i`$ and $`p^b_i`$, the equations are

```math
\begin{aligned}
p^n_i x^n_i &= p^a_i a_i + p^b_i b_i && (1) \\
x^n_i &= D^n_i \left( \delta^n_i a_i^{\rho} + (1 - \delta^n_i) b_i^{\rho} \right)^{1 / \rho} && (2) \\
a_i &= b_i \left( \frac{p^b_i}{p^a_i} \cdot \frac{\delta^n_i}{1 - \delta^n_i} \right)^{\sigma^n_i} && (3)
\end{aligned}
```

where $`\delta^n_i`$, $`D^n_i`$ and $`\sigma^n_i`$ are the weight, the scale and the elasticity (`weight`, `scale`, `elasticity`), and $`\rho = 1 - 1 / \sigma^n_i`$ also depends on the stage and the sector. As in the source, these elasticities and $`\epsilon_i`$ are 1.2 times the numbers in the data, except for `supply`.

1. A stage costs as much as its inputs.
2. The two inputs make the amount of the stage.
3. This is the cheapest mix of the two inputs.

There are two exceptions. Infrastructure has no self-employed people, so its first stage only has capital: $`x^n_i = D^n_i K_i`$ and $`p^n_i x^n_i = k_i K_i`$. Only imports of capital goods differ from goods made at home. For the other sectors, the last stage is $`x^{\text{supply}}_i = x^{\text{output}}_i + \hat m_i`$ with equal prices.

**Parameters**

- $`K_i, G_i`$: capital with land, and infrastructure that the sector uses (`capital`, `infrastructure_use`)
- $`\hat l_i, \hat h_i, \hat e_i, \hat m_i`$: people with a wage, self-employed people, exports and imports in the base year (`old_wage_workers`, `old_self_employed`, `old_exports`, `old_imports`)
- $`a_{ij}, a'_{ij}`$: amount of good $`i`$ in one unit of home and imported inputs of sector $`j`$ (`home_inputs`, `imported_inputs`)
- $`t_i, t'_i, t^C_i, t^M_i, t^Y_i`$: taxes on home inputs, imported inputs, final goods, imports and wages (`home_input_tax`, `imported_input_tax`, `consumption_tax`, `import_tax`, `income_tax`)
- $`\mu_i, \mu^E_i, \mu^M_i`$: trade margins at home, on exports and on imports (`home_margin`, `export_margin`, `import_margin`)
- $`\epsilon_i`$: how strongly foreign buyers react to the price (`export_elasticity`)
- $`v_i, v'_i`$: parts of the investment that are new capital and inventory, which together sum to 1 (`investment_share`, `inventory_share`)
- $`C_i`$: use by the government (`public_consumption`)
- $`\hat p^V_i, \hat x^V_i, \hat p^C_i, \hat w'_r`$: old price and amount of the value added, old consumer price, and old income of a self-employed person (`old_value_added_price`, `old_value_added`, `old_consumer_price`, `old_owner_wage`)
- $`Y_i`$: income from capital and infrastructure at the old prices (`fixed_income`). Outside agriculture, the income from capital is counted after a profit tax of 11%. The income from infrastructure isn't taxed. The capital income of the infrastructure sector is saved, so it isn't part of it.
- $`\lambda_{ir}`$: part of the sector's income that goes to region $`r`$ (`income_share`)
- $`P_r, w_r`$: people in the region and wage (`people`, `worker_wage`)
- $`\gamma_{ir}, \beta_{ir}`$: amount of a good that a person buys first, and part of the remaining money that is spent on it (`basic_need`, `spending_share`)
- $`\alpha_r, \eta_r`$: level and growth of the spending (`spending_level`, `spending_exponent`)
- $`\tau_r`$: part of the transfers that goes to the region (`transfer_share`)
- $`T^G, T^F`$: money for the households from the government and from abroad (`government_transfers`, `foreign_transfers`)
- $`S`$: money that flows in from abroad and is invested (`foreign_saving`)

**Variables**, all at least 0.001 except $`c_{ir}`$, which is at least $`P_r \gamma_{ir} + 0.1`$

- $`x^n_i, p^n_i`$: amount and price of each stage (`amount`, `price`). The market price is $`p_i = p^{\text{supply}}_i`$.
- $`h_i, l_i`$: self-employed people and people with a wage (`self_employed`, `wage_workers`). Infrastructure has no $`h_i`$.
- $`w'_r`$: income of a self-employed person (`owner_wage`)
- $`k_i, g_i`$: prices for the use of capital and of infrastructure (`capital_return`, `rent`)
- $`u_i, u'_i`$: home and imported inputs (`home_use`, `imported_use`)
- $`m_i`$: imports of capital goods (`capital_imports`). For all other goods, $`m_i = \hat m_i`$.
- $`e_i`$: exports (`exports`), only for goods with $`\hat e_i > 0`$
- $`s`$: services for trade (`trade_services`)
- $`F`$: goods for investment (`investment`)
- $`p^C_i`$: price for buyers (`consumer_price`)
- $`y_r`$: real income of a person (`real_income`)
- $`c_{ir}`$: goods that the households buy (`consumption`)

The prices of the inputs in the table are $`k_i`$ for capital, $`w'_{r_i}`$ for self-employed people, $`w_{r_i}`$ for people with a wage, $`\sum_{j \in I} a_{ji} p_j (1 + t_j)`$ for home inputs, $`\sum_{j \in I} a'_{ji} (1 + \mu^M_j + t'_j)`$ for imported inputs, $`g_i`$ for infrastructure and $`1 + \mu^M_i + t^M_i`$ for capital goods from abroad.

**Other equations**

Labor and households:

```math
\begin{aligned}
\sum_{i \in I \setminus A} (l_i + h_i) &= \sum_{i \in I \setminus A} (\hat l_i + \hat h_i) && & (4) \\
p^C_i &= p_i (1 + t^C_i + \mu_i) && \forall i \in I & (5) \\
P_r y_r &= \sum_{i \in I} \lambda_{ir} \left( (1 - t^Y_i) (w_{r_i} l_i + \hat w'_{r_i} h_i) + Y_i \right) + \tau_r (T^G + T^F) && \forall r \in R & (6) \\
p^C_i c_{ir} &= P_r \left( p^C_i \gamma_{ir} + \beta_{ir} \left( e^{\alpha_r} y_r^{\eta_r} - \sum_{j \in I} \hat p^C_j \gamma_{jr} \right) \prod_{j \in I} \left( \frac{p^C_j}{\hat p^C_j} \right)^{\beta_{jr}} \right) && \forall i \in I, r \in R & (7)
\end{aligned}
```

Trade and goods, where $`f_i = \sum_{r \in R} c_{ir} + v_i F + C_i`$ is the final use at home:

```math
\begin{aligned}
e_i &= \frac{\hat e_i}{p_i^{\epsilon_i}} && \forall i \in I : \hat e_i > 0 & (8) \\
\sum_{i \in I} m_i + \sum_{i, j \in I} a'_{ji} u'_i &= \sum_{i \in I} p_i (1 + \mu^E_i) e_i + S \frac{\sum_{i \in I} v_i p^C_i}{\sum_{i \in I} v_i \hat p^C_i} + T^F \frac{\sum_{i \in I} p^V_i x^V_i}{\sum_{i \in I} \hat p^V_i \hat x^V_i} && & (9) \\
p_{\text{services}} \, s &= \sum_{i \in I} \left( \mu_i p_i f_i + \mu^E_i p_i e_i + \mu^M_i m_i + \sum_{j \in I} a'_{ji} \mu^M_j u'_i \right) && & (10) \\
x^{\text{supply}}_i &= f_i + v'_i F + \sum_{j \in I} a_{ij} u_j + e_i + [i = \text{services}] \, s + [i = \text{infrastructure}] \sum_{j \in I} G_j && \forall i \in I & (11)
\end{aligned}
```

Here $`p^V_i`$ and $`x^V_i`$ are the price and the amount of the stage `value_added`, and $`[\cdot]`$ is 1 if the condition holds and 0 otherwise. In agriculture, the number of self-employed people is fixed: $`h_i = \hat h_i`$ for $`i \in A`$.

The model has no objective. It is a system with as many equations as variables that aren't fixed.

4. Everyone outside agriculture has work, either for a wage or self-employed.
5. Buyers pay the market price, a tax and a trade margin. The tax on food is negative.
6. The real income counts the work and capital at old prices.
7. The households first buy their basic needs. What they spend beyond that depends on the real income and is divided in fixed shares.
8. Foreign buyers take less if the price rises.
9. Imports are paid by exports and money from abroad. The money for the investment grows with the prices of the goods for it, and the transfers grow with the value added.
10. The trade margins pay for services.
11. All goods are used: at home, for the inventory, as inputs or abroad. Services are also used for trade, and infrastructure by all sectors.

**Government budget**

The government spends or saves what it gets from taxes. This should follow from the other equations. The source writes the equation down but doesn't use it in its model, and this model doesn't have it either. The test checks it, and one amount of 2.05 is missing, which is about 0.2% of the taxes: the trade services for the goods that the government uses are part of (10), but in the source the government only pays the market price for these goods. The model here is the same as the source.

**Fitting the parameters**

The source gives the values of the base year. The function `calibrate` in [data_loader.py](data_loader.py) computes the weights and scales of the stages from them, so that the producers would have made the choices of the base year if the price of each stage were 1.

**Difference from the source**

The source has many more variables and equations. Those for taxes, savings, nominal incomes, price indices and national accounts don't change the equilibrium and are left out here. The equilibrium is the same.

## Run it

```bash
uv run python minlplib/india_equilibrium/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in the folder [data](data) and in [data_loader.py](data_loader.py).

## Results

PATH, GAMSPy's default solver for this model, solved the system. It needs a good start: it begins with the amounts and workers of the base year. From round numbers alone, it didn't find the equilibrium.

| Instance | Variables | Constraints | Welfare | Reference value | Type |
|---|---|---|---|---|---|
| `gancns` | 136 (1 fixed) | 135 | 6,395.5444 | 6,395.5444 | Published |

MINLPLib gives the value 0 for this instance, which only shows that the system has a solution. The reference value here is from the solution that MINLPLib publishes, where it is the variable `x337`. It is the welfare in the source:

```math
\sum_{r \in R} \prod_{i \in I} (c_{ir} - P_r \gamma_{ir})^{\beta_{ir}} + 7 F
```

| | Market price | Supply |
|---|---|---|
| Agriculture | 1.0043 | 3,494.54 |
| Consumer goods | 1.0065 | 1,105.24 |
| Capital goods | 0.9763 | 936.68 |
| Intermediate goods | 0.9829 | 1,041.70 |
| Infrastructure | 1.0647 | 336.74 |
| Services | 1.0023 | 2,047.25 |

The amounts are in units of 100 million rupees.

## Source

- **Problem:** Mitra and Tendulkar [2]. We had no access to the report, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`gancns`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_gancns.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`gancns`](https://www.minlplib.org/gancns.html).
2. P. Mitra and S. Tendulkar, *Coping with Internal and External Exogenous Shocks: India*, The World Bank (1986).
