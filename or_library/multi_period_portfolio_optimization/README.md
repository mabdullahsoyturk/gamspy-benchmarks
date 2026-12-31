# Multi-period portfolio optimization

Improve an existing portfolio by buying and selling assets, and then hold it for several periods. The new portfolio should have a low risk, and its mean return must reach a target. Each trade costs money, and the total cost is limited. This is also called *portfolio rebalancing*.

- **Costs:** a trade has a fixed cost, and also a cost for each unit. So many small trades are expensive.
- **Horizon:** the costs are paid once, but the new portfolio is held for several periods. The limit on the costs says how much it is worth to change the portfolio now.

It extends the [single-period problem](../single_period_portfolio_optimization/README.md), which starts without a portfolio and has no costs.

## Formulation

**Sets**

- $`i, j \in I`$: assets
- $`d \in \{\text{buy}, \text{sell}\}`$: directions of a trade

**Parameters**

- $`\mu_i`$: mean return of asset $`i`$ (`mean` in the code)
- $`\sigma_{ij}`$: covariance between the returns of $`i`$ and $`j`$ (`covariance` in the code)
- $`R`$: target for the mean return (`data.target` in the code)
- $`p_i`$: price of one unit (`price` in the code)
- $`h_i`$: units in the current portfolio (`held` in the code)
- $`f_{id}`$, $`g_{id}`$: cost of a trade, fixed and for each unit (`fixed` and `unit` in the code)
- $`l_{id}`$, $`u_{id}`$: smallest and largest trade in units (`least` and `most` in the code)
- $`D`$: limit for the cost of all trades (`data.budget` in the code)
- $`K`$: largest number of assets in the new portfolio (`data.count` in the code)
- $`M`$: value of the current portfolio plus new cash (`money` in the code)

**Variables**

- $`x_i \ge 0`$: units in the new portfolio (`units` in the code)
- $`w_i \ge 0`$: share of the money that is in asset $`i`$ (`share` in the code)
- $`z_i \in \{0, 1\}`$: 1 if the new portfolio has asset $`i`$ (`hold` in the code)
- $`a_{id} \ge 0`$: units in a trade (`amount` in the code)
- $`y_{id} \in \{0, 1\}`$: 1 if there is a trade (`trade` in the code)
- $`C \in [0, D]`$: cost of all trades (`cost` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{i,j} \sigma_{ij} w_i w_j \\
\text{s.t.}\quad & x_i = h_i + a_{i,\text{buy}} - a_{i,\text{sell}} && i \in I \\
& l_{id} y_{id} \le a_{id} \le u_{id} y_{id} && i \in I,\ d \\
& \sum_d y_{id} \le 1 && i \in I \\
& C = \sum_{i,d} (f_{id} y_{id} + g_{id} a_{id}) \\
& \sum_i p_i x_i = M - C \\
& w_i = p_i x_i / M && i \in I \\
& \sum_i (\mu_i - R) w_i \ge 0 \\
& w_i \le z_i && i \in I \\
& \sum_i z_i \le K
\end{aligned}
```

- **Trades:** buying and selling change the portfolio. Each trade has a smallest and a largest size, and nobody buys and sells the same asset.
- **Money:** the new portfolio is worth as much as the old one, plus new cash and minus the costs.
- **Return:** the mean return of the new portfolio is $`\sum_i \mu_i p_i x_i / \sum_i p_i x_i`$. Multiplied by the value of the portfolio, the rule becomes linear.
- **Shares:** they are parts of the money before the trades, because then the variance is quadratic. The costs are 4 to 5% of the money in the problems below, so the new shares add up to about 0.95. This makes the variance of the model 8 to 10% lower than the one of the new portfolio itself.

The units are continuous, as in the source. In practice, whole units are necessary, but the numbers are large enough for rounding.

**Numbers:** the returns are in percent in the objective, so the variances are 10,000 times larger. With the original numbers, they would be so small that CPLEX reports solutions as optimal that aren't. For `portreb4`, the variance was up to about 20% too high, depending on the settings.

Because of rounding in the files, some covariance matrices aren't quite positive semidefinite, and CPLEX rejects `portreb6`. The code therefore makes the variance of each asset larger by a factor of $`1 + 10^{-8}`$, which doesn't change any digit in the results below.

## Run it

```bash
uv run python or_library/multi_period_portfolio_optimization/gamspy_model.py                   # portreb1, 31 assets
uv run python or_library/multi_period_portfolio_optimization/gamspy_model.py portreb1-0.005    # mean return of 0.5% a week
uv run python or_library/multi_period_portfolio_optimization/gamspy_model.py portreb5          # 225 assets
```

A name has one or two parts: the file, and the target for the mean return. Without a target, the new portfolio needs at least the mean return of the current one.

`portreb1` to `portreb4` fit the demo license. The others don't.

The model names CPLEX as its solver, because GAMSPy's default solver for this type of model, SBB, isn't reliable here. For `portreb1`, it stopped at its node limit with a variance that was 23% too high. For `portreb2`, it found no portfolio at all.

## Data

The seven files have 31 to 1,317 assets. The first five have the same assets as `port1` to `port5` of the single-period problem. The current portfolio always has ten assets, the new one can have at most ten, and there is no new cash.

## Results

CPLEX solved all problems in this table to proven optimality. We found no published variances for single problems. The variance is for returns in percent.

| Problem | Assets | Target | Variables | Constraints | Variance | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `portreb1` | 31 | 0.003074 | 218 | 252 | 7.044395 | 7.044395 | Proven |
| `portreb1-0.005` | 31 | 0.005000 | 218 | 252 | 10.771040 | 10.771040 | Proven |
| `portreb2` | 85 | 0.001359 | 596 | 684 | 1.659444 | 1.659444 | Proven |
| `portreb3` | 89 | 0.003076 | 624 | 716 | 2.225514 | 2.225514 | Proven |
| `portreb4` | 98 | 0.002509 | 687 | 788 | 1.509205 | 1.509205 | Proven |
| `portreb4-0.005` | 98 | 0.005000 | 687 | 788 | 3.037560 | 3.037560 | Proven |
| `portreb5` | 225 | -0.001150 | 1,576 | 1,804 | 3.915768 | 3.915768 | Proven |
| `portreb6` | 457 | 0.003546 | 3,200 | 3,660 | 3.353802 | 3.353802 | Proven |

The current portfolio of `portreb1` has a variance of 12.806773, and the new one has 7.7258 if its shares add up to 1. So the trades reduce the variance by 40%. `portreb1-0.007` has no solution: no allowed trades reach this mean return.

The largest problem, `portreb7`, has 1,317 assets, 9,220 variables and 10,540 constraints. Within a time limit of 30 minutes, CPLEX found a portfolio with a variance of 1.762152. The lower bound was 1.589017, so a gap of 9.8% was left.

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/portrebinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** M. Woodside-Oriakhi, C. Lucas and J. E. Beasley, ["Portfolio rebalancing with an investment horizon and transaction costs"](https://doi.org/10.1016/j.omega.2012.03.003), *Omega* 41(2) (2013), 406–420.
- **Formulation:** M. Woodside-Oriakhi, [*Portfolio optimisation with transaction cost*](https://bura.brunel.ac.uk/handle/2438/5839), PhD thesis, Brunel University (2011), Section 3.3. We changed two rules: the thesis needs exactly the target return and exactly $`K`$ assets, but OR-Library calls $`K`$ a maximum. We also left out its limits for the share of one asset and for the number of trades, because the files have no values for them.

The paper from 2013 isn't freely available, so we used the thesis. Its model has no number of periods. The paper may use one to compare the costs with the returns.
