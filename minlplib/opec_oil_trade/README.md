# Oil trade and production of OPEC

From 1971 to 1974, the oil price rose from 3.50 to 10 dollars a barrel. OPEC, a group of large oil exporters, can set it. A high price brings in more money now. But it also makes others invest in new wells and other energy, so OPEC sells less a few years later. Plan the prices from 1974 to 1990.

This is the problem of the instance `otpop` of MINLPLib [1]. The World Bank used the model in 1974 for a study on energy, and it was published by Blitzer, Meeraus and Stoutjesdijk [2].

## Formulation

**Sets**

- $`t \in T`$: years from 1974 to 1990 (`planned` in the code), where $`T^0`$ are the years from 1969 to 1974, whose prices are known (`known`)
- $`n \in N = \{0, 1, 2\}`$: a year and the two before it, which people have in mind when they expect a price

**Parameters**

- $`D_t`$: demand of the world for energy, which grows by 4% a year (`demand`)
- $`K_t`$: largest sales of OPEC (`capacity`)
- $`S_t`$: money that OPEC spends (`spending`)
- $`v_t = 1.03^{1990 - t}`$: value of a dollar in the last year, with 3% interest (`final_value`)
- $`\alpha_n`$: weight of the year in the expected price (`memory`)
- $`\beta = 0.2`$: how the supply of others reacts to the current price (`supply_elasticity`)
- $`\rho`$: how their investments react to the expected price (`reaction`)
- $`\hat{p}_t`$: price that is to be reached, which grows by 2% a year (`target_price`)

**Variables**

- $`p_t \ge 1`$: price of a barrel in dollars (`price`), fixed for $`t \in T^0`$
- $`0 \le x_t \le K_t`$: oil that OPEC sells (`sales`), fixed for 1974
- $`a_t`$: capacity of the other suppliers (`others`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{t \in T} \left( v_t \left( 0.365 \cdot 0.75 \, p_t x_t - S_t \right) + 0.25 \cdot 0.365 \, p_{1990} \left( K_t - x_t \right) \right) \\
\text{s.t.} \quad & x_t = D_t - a_t p_t^\beta && \forall t \in T \\
& a_t = a_{t-1} + \rho D_{t-1} \left( \sum_{n \in N} \alpha_n p_{t-4-n} - 3 \right) && \forall t \in T \setminus \{1974\}
\end{aligned}
```

The objective is the wealth of OPEC in 1990 in billion dollars. It has two parts:

- **Money:** a quarter of the price pays for production and delivery. The rest, minus the spending, is invested with interest. The number 0.365 turns millions of barrels a day into billions of barrels a year.
- **Oil in the ground:** the oil that OPEC could have sold but didn't counts with a quarter of the last price.

The constraints say, in order:

1. The others supply first, and OPEC sells the rest of the demand. The demand doesn't depend on the price.
2. An investment of others takes four years. Their capacity grows if the expected price is above 3 dollars, and shrinks if it is below. If it is 9 dollars and stays the same, they supply all of the growth, so $`\rho = 0.04 / (9^\beta \cdot (9 - 3))`$.

**Second goal**

The source has another goal: reach the target prices as closely as possible.

```math
\min \sum_{t \in T} \left( p_t - \hat{p}_t \right)^2
```

MINLPLib only has this version. It is easy, because the target prices themselves are allowed, so the best value is 0.

## Run it

```bash
uv run python minlplib/opec_oil_trade/gamspy_model.py                  # wealth
uv run python minlplib/opec_oil_trade/gamspy_model.py "target price"
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found local optima for both goals.

| Goal | Variables | Constraints | Value | Reference value | Type |
|---|---|---|---|---|---|
| Target price (`otpop`) | 56 | 33 | 0 | 0 [1] | Published |
| Wealth | 56 | 33 | 4,217.80 | none | |

A sum of squares can't be below 0, so the solution for the target price is a global optimum. The problem for the wealth is nonconvex, and we found no published value for it. We don't know if the solution is a global optimum, but the solver ended at the same value from 100 different starts.

| | 1974 | 1975 | 1978 | 1982 | 1986 | 1987 | 1990 |
|---|---|---|---|---|---|---|---|
| Price for the most wealth (dollars) | 10.00 | 21.05 | 6.40 | 2.58 | 6.98 | 72.62 | 146.32 |
| Sales (million barrels a day) | 29.4 | 23.1 | 44.3 | 52.1 | 55.7 | 10.5 | 0 |
| Target price (dollars) | 10.00 | 10.20 | 10.82 | 11.72 | 12.68 | 12.94 | 13.73 |
| Sales (million barrels a day) | 29.4 | 32.4 | 37.7 | 31.9 | 20.8 | 17.1 | 3.1 |

The most profitable plan has a high price in 1975. Then oil is cheap until 1986, and OPEC sells all that it can produce from 1977 to 1986. From 1987 on, the price is very high. This isn't good advice, but a weakness of the model: it ends in 1990, so nobody can react any more to a price after 1986, because investments take four years. The high last price also makes the oil in the ground more valuable, which is 2,836 of the 4,218 billion dollars. With the target prices, the wealth is 1,606 billion dollars.

## Source

- **Problem:** Blitzer, Meeraus and Stoutjesdijk [2]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`otpop`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_otpop.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`otpop`](https://www.minlplib.org/otpop.html).
2. C. Blitzer, A. Meeraus and A. Stoutjesdijk, "A dynamic model of OPEC trade and production", *Journal of Development Economics* 2, 4 (1975), pages 319-335.
