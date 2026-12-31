# Index tracking

Choose a few stocks whose value moves like a stock index. An index such as the DAX 100 has many stocks. Buying all of them is expensive, so an *index fund* often holds only some.

- **Aim:** in the past, the returns of the portfolio should have been as close as possible to those of the index. The hope is that this stays so.
- **Trades:** there already is a portfolio. Each trade costs money, and the total cost is limited.

It is related to [multi-period portfolio optimization](../multi_period_portfolio_optimization/README.md). There, the portfolio should have a low risk. Here, it should do what the index does.

## Formulation

**Sets**

- $`i \in I`$: stocks
- $`t \in T`$: weeks
- $`d \in \{\text{buy}, \text{sell}\}`$: directions of a trade

**Parameters**

- $`r_{it}`$, $`R_t`$: return of stock $`i`$ and of the index in week $`t`$ (`stock_return` and `index_return` in the code). It is $`100 \ln(P_t / P_{t-1})`$, where $`P_t`$ is the price at the end of week $`t`$. For small changes, this *logarithmic return* is close to the change in percent
- $`h_i`$: share of stock $`i`$ in the current portfolio (`held` in the code)
- $`K`$: number of stocks in the new portfolio (`data.count` in the code)
- $`\varepsilon`$: smallest share of a stock in the new portfolio (`data.least` in the code)
- $`g`$: cost of a trade as a share of its value (`data.unit_cost` in the code)
- $`f`$: cost of a trade of any size, as a share of the money (`data.fixed_cost / data.money` in the code)
- $`\gamma`$: limit for the cost of all trades, as a share of the money (`data.budget` in the code)

**Variables**

- $`w_i \ge 0`$: share of stock $`i`$ in the new portfolio (`share` in the code)
- $`z_i \in \{0, 1\}`$: 1 if the new portfolio has stock $`i`$ (`hold` in the code)
- $`a_{id} \ge 0`$: size of a trade (`amount` in the code)
- $`y_{id} \in \{0, 1\}`$: 1 if there is a trade (`trade` in the code)
- $`C \in [0, \gamma]`$: cost of all trades (`cost` in the code)
- $`e_t \ge 0`$: difference between the returns of the portfolio and the index (`gap` in the code)

All shares are parts of the money before paying for the trades.

**Model**

```math
\begin{aligned}
\min\quad & \frac{1}{|T|} \sum_t e_t \\
\text{s.t.}\quad & e_t \ge \sum_i r_{it} \frac{w_i}{1 - \gamma} - R_t && t \in T \\
& e_t \ge R_t - \sum_i r_{it} \frac{w_i}{1 - \gamma} && t \in T \\
& w_i = h_i + a_{i,\text{buy}} - a_{i,\text{sell}} && i \in I \\
& a_{i,\text{buy}} \le y_{i,\text{buy}} && i \in I \\
& a_{i,\text{sell}} \le h_i y_{i,\text{sell}} && i \in I \\
& \sum_d y_{id} \le 1 && i \in I \\
& C = \sum_{i,d} (g a_{id} + f y_{id}) \\
& \sum_i w_i = 1 - C \\
& \sum_i z_i = K \\
& \varepsilon z_i \le w_i \le z_i && i \in I
\end{aligned}
```

- **Difference:** two rules make $`e_t`$ at least as large as the difference, whether the portfolio or the index is better. The objective makes it exactly as large. So the absolute value becomes linear.
- **Trades:** they change the portfolio, and nobody buys and sells the same stock.
- **Money:** the new portfolio is worth as much as the old one minus the costs.
- **Stocks:** the new portfolio has exactly $`K`$ stocks, each with at least the smallest share.

The model follows the source, which makes some simplifications:

- **Return of the portfolio:** it is the weighted mean of the returns of the stocks. This isn't exact for two reasons: the returns are logarithmic, and the prices change the shares every week.
- **Costs:** dividing by $`1 - \gamma`$ assumes that the trades cost as much as allowed. The limit is at most 1% in our problems, so this makes little difference.
- **Fractions:** the portfolio can have fractions of a stock.
- **Empty trades:** the rules also allow to pay the fixed cost for a trade of size zero.

We use shares instead of units of stocks. This changes nothing, because each stock has a fixed price in the last week.

## Run it

```bash
uv run python or_library/index_tracking/gamspy_model.py                     # indtrack1-0.01, 31 stocks
uv run python or_library/index_tracking/gamspy_model.py indtrack1-0.0025    # trades can cost at most 0.25%
uv run python or_library/index_tracking/gamspy_model.py indtrack3-0.0025    # 89 stocks
```

A name has two parts: the file, and the limit for the cost of the trades as a share of the money.

`indtrack1` to `indtrack5` fit the demo license. The others don't.

## Data

OR-Library only has weekly prices: 291 for the index and for each stock. The first five files are from the Hang Seng, DAX 100, FTSE 100, S&P 100 and Nikkei 225. `indtrack6`, `indtrack7` and `indtrack8` are larger. The last two have one more stock than their first line says.

The other numbers come from the source:

- **Weeks:** the model uses the first 145 returns. The other half is for checking how well the portfolio follows the index later.
- **Current portfolio:** 1,000,000 was invested in week 0, in equal parts, in the first ten stocks of the file. The trades happen in week 145.
- **New portfolio:** it has ten stocks, each with a share of at least 1%.
- **Costs:** each trade costs 100 plus 1% of its value.

## Results

CPLEX, GAMSPy's default solver for this model, solved all problems in this table to proven optimality. The difference is in percent for each week. The published values come from Table 3.4 in the source. In percent, they have three decimals.

| Problem | Stocks | Variables | Constraints | Mean difference | Reference value | Type |
|---|---|---|---|---|---|---|
| `indtrack1-0.0025` | 31 | 332 | 479 | 0.97532 | 0.975 | Published |
| `indtrack1-0.005` | 31 | 332 | 479 | 0.68722 | 0.687 | Published |
| `indtrack1-0.0075` | 31 | 332 | 479 | 0.52641 | 0.52641 | Proven |
| `indtrack1-0.01` | 31 | 332 | 479 | 0.38115 | 0.381 | Published |
| `indtrack2-0.0025` | 85 | 656 | 803 | 1.05427 | 1.054 | Published |
| `indtrack2-0.005` | 85 | 656 | 803 | 0.77480 | 0.775 | Published |
| `indtrack3-0.0025` | 89 | 680 | 827 | 0.80270 | 0.803 | Published |
| `indtrack3-0.005` | 89 | 680 | 827 | 0.66184 | 0.66184 | Proven |
| `indtrack4-0.0025` | 98 | 734 | 881 | 0.77306 | 0.773 | Published |
| `indtrack5-0.0025` | 225 | 1,496 | 1,643 | 0.57370 | 0.57370 | Proven |
| `indtrack6-0.0025` | 457 | 2,888 | 3,035 | 1.27966 | 1.27966 | Proven |

For `indtrack1-0.0075`, `indtrack3-0.005` and `indtrack5-0.0025`, the source stopped after an hour without a proof. Its best values were 0.526, 0.662 and 0.574, and our results show that they are optimal.

A higher cost limit allows more trades, which makes the problem much harder. For `indtrack5-0.01`, CPLEX found a portfolio with a mean difference of 0.38664 within a time limit of 30 minutes. This is better than the best value of the source, 0.403. The lower bound was 0.18970, so a gap of 51% was left.

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/indtrackinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** J. E. Beasley, N. Meade and T.-J. Chang, ["An evolutionary heuristic for the index tracking problem"](https://doi.org/10.1016/S0377-2217(02)00425-3), *European Journal of Operational Research* 148(3) (2003), 621–643. N. A. Canakgoz and J. E. Beasley, ["Mixed-integer programming approaches for index tracking and enhanced indexation"](https://doi.org/10.1016/j.ejor.2008.03.015), *European Journal of Operational Research* 196(1) (2009), 384–399.
- **Formulation and published values:** H. Mezali, [*Methods for solving problems in financial portfolio construction, index tracking and enhanced indexation*](https://bura.brunel.ac.uk/handle/2438/10183), PhD thesis, Brunel University (2013), Chapter 3. This is the model that it calls MINIAVERAGE.
