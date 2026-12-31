# Single-period portfolio optimization

Divide money between assets, such as stocks, so that the mean return reaches a target and the risk is as low as possible. The risk is the variance of the portfolio's return. This is the famous model by Markowitz.

- **Spreading the risk:** the returns of the assets don't always move together. So a mix of assets often has a lower variance than each asset alone.
- **Efficient frontier:** a higher target needs more risk. The best variances for all targets form a curve, the *efficient frontier*.
- **Number of assets:** in practice, a portfolio should only have a few assets, and no tiny shares. With such rules, the problem needs binary variables and is much harder.

## Formulation

**Sets**

- $`i, j \in I`$: assets

**Parameters**

- $`\mu_i`$: mean return of asset $`i`$ (`mean` in the code)
- $`\sigma_{ij}`$: covariance between the returns of $`i`$ and $`j`$. It is the correlation times both standard deviations (`covariance` in the code)
- $`R`$: target for the mean return (`data.target` in the code)
- $`K`$: number of assets in the portfolio (`data.count` in the code)
- $`\varepsilon`$: smallest share of an asset in the portfolio (`data.least` in the code)

**Variables**

- $`w_i \ge 0`$: share of the money that goes into asset $`i`$ (`share` in the code)
- $`z_i \in \{0, 1\}`$: 1 if the portfolio has asset $`i`$ (`pick` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{i,j} \sigma_{ij} w_i w_j \\
\text{s.t.}\quad & \sum_i w_i = 1 \\
& \sum_i \mu_i w_i = R \\
& \sum_i z_i = K \\
& \varepsilon z_i \le w_i \le z_i && i \in I
\end{aligned}
```

- **Shares:** all money is invested, and the portfolio reaches the target.
- **Assets:** the portfolio has exactly $`K`$ assets, as in the source. Many later papers allow fewer. Each has at least the smallest share, and all other assets have none.

If any assets are allowed, $`K`$ is the number of all assets and $`\varepsilon = 0`$. Then all $`z_i`$ are 1, and the last two rules have no effect.

**Numbers:** the returns are in percent in the objective, so the variances are 10,000 times larger than those in OR-Library's files. With the original numbers, they would be so small that CPLEX sometimes reports portfolios as optimal that aren't. For `port2` with the target of point 954 and 15 assets, one thread gave a variance that was 0.1% too high.

## Run it

```bash
uv run python or_library/single_period_portfolio_optimization/gamspy_model.py                  # port1-1000
uv run python or_library/single_period_portfolio_optimization/gamspy_model.py port1-1000-10    # exactly 10 assets
uv run python or_library/single_period_portfolio_optimization/gamspy_model.py port5-1000-10    # 225 assets
```

A name has two or three parts:

- **File:** `port1` to `port5`.
- **Point:** OR-Library has 2,000 points of the efficient frontier for each file, from the highest mean return to the lowest variance. The target is the mean return of this point.
- **Number of assets:** if it is there, each asset in the portfolio needs a share of at least 1%. Chang et al. use the same share, and 10 assets.

All problems fit the demo license.

The model names CPLEX as its solver. GAMSPy's default solver for this type of model, SBB, can't prove that a portfolio is the best one. For `port4-1000-10`, it stops at its node limit with a variance that is about 3% higher.

## Data

The five files have weekly data of stock markets from 1992 to 1997:

| File | Stock market | Assets |
|---|---|---|
| `port1` | Hang Seng (Hong Kong) | 31 |
| `port2` | DAX 100 (Germany) | 85 |
| `port3` | FTSE 100 (UK) | 89 |
| `port4` | S&P 100 (USA) | 98 |
| `port5` | Nikkei (Japan) | 225 |

The files `portef1` to `portef5` have the points of the efficient frontier.

## Results

CPLEX solved all problems in this table to proven optimality. The variance is for returns in percent. The published values come from OR-Library's frontier. We found no published variances for exactly 10 assets.

| Problem | Assets | Target | Variables | Constraints | Variance | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `port1-1` | 31 | 0.0108650 | 62 | 65 | 47.75501 | 47.75501 | Published |
| `port1-1000` | 31 | 0.0068266 | 62 | 65 | 10.58597 | 10.58597 | Published |
| `port1-2000` | 31 | 0.0027843 | 62 | 65 | 6.42257 | 6.42257 | Published |
| `port2-1000` | 85 | 0.0059500 | 170 | 173 | 2.70406 | 2.70406 | Published |
| `port5-1000` | 225 | 0.0020221 | 450 | 453 | 3.91826 | 3.91826 | Published |
| `port1-1000-10` | 31 | 0.0068266 | 62 | 65 | 10.73543 | 10.73543 | Proven |
| `port2-1000-10` | 85 | 0.0059500 | 170 | 173 | 2.71793 | 2.71793 | Proven |
| `port3-1000-10` | 89 | 0.0052886 | 178 | 181 | 3.25113 | 3.25113 | Proven |
| `port4-1000-10` | 98 | 0.0055679 | 196 | 199 | 3.14905 | 3.14905 | Proven |
| `port5-1000-10` | 225 | 0.0020221 | 450 | 453 | 3.92035 | 3.92035 | Proven |

`port1-1-10` has no solution. The first point is the highest mean return, and only one asset has it.

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/portinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** T.-J. Chang, N. Meade, J. E. Beasley and Y. M. Sharaiha, ["Heuristics for cardinality constrained portfolio optimisation"](https://doi.org/10.1016/S0305-0548(99)00074-X), *Computers & Operations Research* 27(13) (2000), 1271–1302.
- **Formulation:** the model in the same paper, with a fixed target for the mean return.
