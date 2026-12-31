# Worst case of an option portfolio

A portfolio contains futures and options that end on three dates. Some were bought and others sold. Their value depends on the interest rate and on how much prices move, and both can change within limits. Find the lowest value that the portfolio can have.

This is the problem of the instance `worst` of MINLPLib [1]. It is from a chapter by Dahl, Meeraus and Zenios [2].

- A **future** is the duty to buy one unit on a date at a price that was agreed before.
- A **call option** is the right, but not the duty, to buy one unit on a date at a fixed price, the strike.
- A **put option** is the right to sell one unit in the same way.

## Formulation

**Sets**

- $`t \in T`$: dates on which contracts end
- $`k \in K`$: contracts, where $`F_t`$, $`C_t`$ and $`P_t`$ are the futures, calls and puts of date $`t`$ (`futures`, `calls` and `puts` in the code)

**Parameters**

- $`\tau_t`$: years until the date (`years`)
- $`s_t`$: price today of what the contracts are about (`spot_price`)
- $`a_k`$: agreed price of a future (`price`)
- $`x_k`$: strike of an option (`strike`)
- $`u_k`$: units in the portfolio, which are negative if they were sold (`units`)

**Variables**

- $`\underline{r}_t \le r_t \le \overline{r}_t`$: interest rate (`rate`)
- $`\underline{\sigma}_t \le \sigma_t \le \overline{\sigma}_t`$: volatility, which says how much the price moves (`volatility`)

**Model**

```math
\min \sum_{t \in T} \left( \sum_{k \in F_t} u_k \left( f_t - a_k \right) + \sum_{k \in C_t} u_k c_{tk} + \sum_{k \in P_t} u_k p_{tk} \right)
```

There are no constraints besides the limits of the variables. The price $`f_t`$ of a new future and the values $`c_{tk}`$ of a call and $`p_{tk}`$ of a put follow from the rate and the volatility:

```math
\begin{aligned}
f_t & = s_t e^{r_t \tau_t} \\
c_{tk} & = e^{-r_t \tau_t} \left( f_t N(d_{tk}) - x_k N(d_{tk} - \sigma_t \sqrt{\tau_t}) \right) \\
p_{tk} & = e^{-r_t \tau_t} \left( x_k N(-d_{tk} + \sigma_t \sqrt{\tau_t}) - f_t N(-d_{tk}) \right) \\
d_{tk} & = \frac{\ln (f_t / x_k)}{\sigma_t \sqrt{\tau_t}} + \frac{\sigma_t \sqrt{\tau_t}}{2}
\end{aligned}
```

This is the formula of Black for options on futures. $`N`$ is the distribution function of the standard normal distribution, which is `errorf` in GAMSPy.

As in the source, the gain of a future isn't discounted, and the prices that were paid for the options don't count. The source has contracts on two issues. Both issues have the same price, so we don't distinguish them.

**A mistake in the source**

The model in the GAMS Model Library has `f - price * units` for the futures instead of `(f - price) * units`, so it adds the price of a single unit to a much larger number. MINLPLib has the same formula. Its value of 20,762,609.21 therefore isn't the value of the portfolio. We corrected the formula.

## Run it

```bash
uv run python minlplib/option_portfolio/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Lowest value | Reference value | Type |
|---|---|---|---|---|---|
| `worst` | 5 | 0 | -22,172.96 | -22,172.96 | Computed |

The volatility of June doesn't count, because only futures end in June.

The solution is a global optimum. The rate and the volatility of a date only matter for the contracts of this date, so the problem falls into three small ones. The test computes the value for a grid of 101 rates and 101 volatilities for each date, and finds nothing lower. With the mistake of the source, the same search gives the published value.

| Date | Rate | Limits | Volatility | Limits |
|---|---|---|---|---|
| June | 0.05245 | 0.05245 to 0.0857 | any | 0.0388 to 0.0788 |
| October | 0.0950 | 0.06175 to 0.0950 | 0.0768 | 0.0368 to 0.0768 |
| January | 0.0939 | 0.0619 to 0.0939 | 0.0368 | 0.0368 to 0.0768 |

All of them are at a limit. In January, for example, the portfolio has a duty to sell 290,000 units, which is worst when the price is high, and a high rate gives a high price.

## Source

- **Problem:** Dahl, Meeraus and Zenios [2]. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`worst`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_worst.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`worst`](https://www.minlplib.org/worst.html).
2. H. Dahl, A. Meeraus and S. A. Zenios, "Some Financial Optimization Models: Risk Management", in S. A. Zenios (ed.), *Financial Optimization*, Cambridge University Press (1993).
