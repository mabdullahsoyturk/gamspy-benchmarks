# Ore selection

A gold mine is divided into blocks. For each block, the mine must decide what to do with the rock: throw it away, or recover the gold with one of three methods. Better methods recover more gold but cost more.

- **Uncertain grades:** nobody knows exactly how much gold is in a block. Instead, there are many simulations of the whole mine, which are all equally likely.
- **Payoff and risk:** the mean payoff should be high. At the same time, simulations with a payoff below a target are bad, and large gaps are much worse than small ones.

Without the risk, each block could be decided alone. The risk connects them, because it depends on the payoff of the whole mine.

## Formulation

**Sets**

- $`b \in B`$: blocks
- $`k \in K`$: waste, dump leach, heap leach and mill (`k` in the code)
- $`s \in S`$: simulations

**Parameters**

- $`g_{sb}`$: value of all gold in a block, which is its grade times the price and the weight (`value` in the code)
- $`r_k`$: share of the gold that an option recovers (`recovery` in the code)
- $`c_k`$: cost to mine and process a block (`cost` in the code)
- $`t`$: target for the payoff (`target` in the code)
- $`\rho`$: weight of the risk if the mean payoff has the weight 1 (`risk_factor` in the code)
- $`\lambda = 1 / (1 + \rho)`$: weight of the mean payoff if both weights add up to 1

**Variables**

- $`x_{bk} \in \{0, 1\}`$: 1 if block $`b`$ is processed with option $`k`$ (`choose` in the code)
- $`y_b`$: share of the gold that is recovered (`recovered` in the code)
- $`C`$: cost of all blocks (`total_cost` in the code)
- $`w_s`$: payoff of the mine in simulation $`s`$ (`payoff` in the code)
- $`m_s \ge 0`$: missing payoff if the target isn't reached (`shortfall` in the code)

**Model**

```math
\begin{aligned}
\max\quad & \frac{\lambda}{|S|} \sum_s w_s - \frac{1 - \lambda}{|S|} \sum_s m_s^2 \\
\text{s.t.}\quad & \sum_k x_{bk} = 1 && b \in B \\
& y_b = \sum_k r_k x_{bk} && b \in B \\
& C = \sum_{b,k} c_k x_{bk} \\
& w_s = \sum_b g_{sb} y_b - C && s \in S \\
& m_s \ge t - w_s && s \in S
\end{aligned}
```

- **Risk:** it is the mean of the squared shortfalls. This is called *downside risk*.
- **Recovered gold:** the variables $`y_b`$ and $`C`$ keep the constraints for the payoffs short. Otherwise, each of them would need all four options of all blocks.
- **Units:** the objective is in dollars, but the variables for money are in thousands of dollars, to keep the numbers small.

The paper first describes the problem with a fixed risk and the mean payoff as the objective. Its results, and this model, use the weighted sum.

## Run it

```bash
uv run python or_library/ore_selection/gamspy_model.py              # osp1-0.01, 2,500 blocks
uv run python or_library/ore_selection/gamspy_model.py osp1-0.001   # less weight for the risk
```

A name has two parts: the file and the risk factor $`\rho`$. No problem fits the demo license.

The model names CPLEX as its solver, because it can prove optimality for this type of model.

## Data

The files only have the grades, in grams of gold per ton. The other numbers come from the paper:

| Option | Cost per ton | Recovered gold |
|---|---|---|
| Waste | $1.50 | 0% |
| Dump leach | $3.525 | 45% |
| Heap leach | $5.775 | 70% |
| Mill | $10.275 | 95% |

A block weighs 12.5 tons, and a gram of gold is worth $9. `osp1` has 2,500 blocks, 100 simulations and a target of $350,000. `osp2` has 78,000 blocks, 25 simulations and a target of $4,550,000.

## Results

CPLEX solved all problems in this table to proven optimality.

| Problem | Blocks | Variables | Constraints | Mean payoff | Target missed | Objective | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `osp1-0.01` | 2,500 | 12,701 | 5,201 | $415,554 | 19% | -984,311.44 | -984,312 [1] | Published |
| `osp1-0.001` | 2,500 | 12,701 | 5,201 | $418,590 | 18% | 275,836.10 | 275,836.10 | Proven |
| `osp1-0.0001` | 2,500 | 12,701 | 5,201 | $427,569 | 14% | 409,952.26 | 409,952.26 | Proven |
| `osp1-0.00001` | 2,500 | 12,701 | 5,201 | $429,734 | 13% | 427,474.95 | 427,474.95 | Proven |
| `osp1-0.000001` | 2,500 | 12,701 | 5,201 | $429,804 | 13% | 429,565.81 | 429,565.81 | Proven |
| `osp2-0.01` | 78,000 | 390,051 | 156,051 | $4,520,616 | 84% | -45,444,391.53 | -45,444,391.53 | Proven |

- **More weight for the risk misses the target more often:** this looks wrong, but the risk is about the size of the gaps, not their number. From `osp1-0.000001` to `osp1-0.01`, the mean of the squared gaps goes down by 41%.
- **Published value:** it comes from a heuristic of the paper, which found almost the best solution.
- **The weight in the paper:** it says $`\lambda = 0.99`$, but its value only fits $`\lambda = 1 / 1.01 \approx 0.9901`$. With exactly 0.99, the optimal objective is -998,310, which is worse than the value of the heuristic. The paper's other weights have the same form: it uses $`\lambda = 1 / 1.0005`$ in one example (p. 164), and the smallest one for `osp2` is 0.970874, which is $`1 / 1.03`$.

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/ospinfo.html), under the [MIT license](../DATA_LICENSE).
- [1] **Formulation, prices and published value:** A. J. Richmond and J. E. Beasley, ["An iterative construction heuristic for the ore selection problem"](https://doi.org/10.1023/B:HEUR.0000026265.47626.23), *Journal of Heuristics* 10(2) (2004), 153–167, with a [free copy](https://martlet.com.au/portfolio/an-iterative-construction-heuristic-for-the-ore-selection-problem-2004/) from the first author's company. The numbers are in Table 2, and the value is in Table 3.
