# Agricultural sector model

A million small farms can grow seven crops. Decide how much land each crop gets, how many animals are kept, who does the work, and how much of each crop is sold at home, exported or imported.

The model finds what happens on a market where nobody is big enough to set the prices. In that case, the total surplus is as high as possible: what the crops are worth to the buyers, minus what it costs to produce them. This is a standard way to simulate a market.

This is the instance `demo7` of MINLPLib [1]. The model is from a World Bank book by Kutcher, Meeraus and O'Mara [2].

## Formulation

Land is in 1,000 hectares, crops are in 1,000 tons and money is in 1,000 dollars. Animals and days of work are in thousands, too.

**Sets**

- $`c \in C`$: crops, and $`C^D \subset C`$: crops that people buy (all but clover)
- $`C^X, C^M \subset C^D`$: crops that can be exported and imported
- $`t \in T`$: months
- $`s \in S`$: seasons, and $`C_s \subset C`$: crops planted in season $`s`$
- $`r \in R`$: recipes for feed

**Parameters**

- $`u_{tc}`$: part of month $`t`$ in which crop $`c`$ is on the field (`land_use` in the code)
- $`w_{tc}`$: days of work in month $`t`$ for a hectare of crop $`c`$ (`work`)
- $`y_c`$, $`k_c`$: yield and cash cost of a hectare of crop $`c`$ (`crop_yield` and `cash_cost`)
- $`p^X_c`$, $`p^M_c`$: export and import price of crop $`c`$ (`export_price` and `import_price`)
- $`\alpha_c`$, $`\beta_c`$: demand line of crop $`c`$: people buy the amount $`q`$ at the price $`\alpha_c + \beta_c q`$ (`top_price` and `gradient`)
- $`f_r`$, $`g_r`$: tons of clover and straw that an animal eats with recipe $`r`$ (`clover` and `straw`)
- $`v`$: tons of straw per hectare of wheat (`straw_yield`)
- $`L`$: land of all farms (`farms` times `farm_size`)
- $`F`$: days per month that all families can work (`family_days` times `farms`)
- $`a^F`$, $`a^H`$: pay per day for families and hired workers (`family_wage` and `hired_wage`)
- $`b`$: days of work per month for an animal (`animal_days`)
- $`h`$: hectares that an animal plows in a season (`animal_plowing`)
- $`e`$: cost of plowing a hectare with a tractor (`tractor_cost`)

The demand line goes through the observed price $`\bar{p}_c`$ and demand $`\bar{q}_c`$. With the price elasticity $`\varepsilon_c`$, it is $`\beta_c = \bar{p}_c / (\bar{q}_c \varepsilon_c)`$ and $`\alpha_c = \bar{p}_c - \beta_c \bar{q}_c`$.

**Variables**, all nonnegative

- $`x_c`$: land for crop $`c`$ (`area`)
- $`n_r`$: animals fed with recipe $`r`$ (`animals`)
- $`z^F_t`$, $`z^H_t`$: days that families and hired workers work in month $`t`$ (`family_work` and `hired_work`)
- $`m_s`$: land plowed by tractors in season $`s`$ (`tractor`)
- $`q_c`$, $`q^X_c`$, $`q^M_c`$: consumption, exports and imports of crop $`c`$ (`consumption`, `exports` and `imports`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{c \in C^D} \left( \alpha_c q_c + \tfrac{1}{2} \beta_c q_c^2 \right) + \sum_{c \in C^X} p^X_c q^X_c - \sum_{c \in C^M} p^M_c q^M_c \\
& - \sum_{c \in C} k_c x_c - \sum_{t \in T} \left( a^F z^F_t + a^H z^H_t \right) - \sum_{s \in S} e \, m_s \\
\text{s.t.} \quad & \sum_{c \in C} u_{tc} x_c \le L && \forall t \in T \\
& \sum_{c \in C} w_{tc} x_c + b \sum_{r \in R} n_r \le z^F_t + z^H_t && \forall t \in T \\
& \sum_{c \in C_s} x_c \le h \sum_{r \in R} n_r + m_s && \forall s \in S \\
& \sum_{r \in R} f_r n_r \le y_{\text{clover}} x_{\text{clover}} \\
& \sum_{r \in R} g_r n_r \le v \, x_{\text{wheat}} \\
& y_c x_c + q^M_c = q_c + q^X_c && \forall c \in C^D \\
& z^F_t \le F && \forall t \in T
\end{aligned}
```

In the constraint before the last one, the trade terms are only there for crops in $`C^M`$ and $`C^X`$. The first sum in the objective is the area below the demand lines. It is what the crops are worth to the buyers. What they pay to the farms is not in the objective, because it is a cost for one side and a revenue for the other.

The demand lines slope downward, so the model is convex and every local optimum is a global one.

## Run it

```bash
uv run python minlplib/agricultural_sector_model/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Surplus (1,000 dollars) | Reference value | Type |
|---|---|---|---|---|---|
| `demo7` | 47 | 34 | 1,589,042.4 | 1,589,042.4 [1] | Published |

MINLPLib minimizes the negative of the objective, so its value is -1,589,042.4.

The only trade is an export of 34 thousand tons of cotton. The animals plow part of the land in summer and all of it in winter, so tractors are only used in summer.

## Source

- **Problem:** Kutcher, Meeraus and O'Mara [2]. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`demo7`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_demo7.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here. The source calls the number of farms 1,000, which only fits its other units if it is in thousands.

References:

1. MINLPLib, instance [`demo7`](https://www.minlplib.org/demo7.html).
2. G. P. Kutcher, A. Meeraus and G. T. O'Mara, *Agriculture Sector and Policy Models*, The World Bank (1988).
