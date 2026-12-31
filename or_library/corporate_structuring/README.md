# Corporate structuring

A company has subsidiaries in many countries, and their profits should reach the parent company. On the way, each country can take taxes. Which country should own which, so that as much money as possible arrives?

- **Detours can pay off:** a dividend can go through other countries, because the tax between two countries depends on both of them. Countries without own profit can be useful as stops.
- **Structure:** each subsidiary with profit has exactly one owner. Countries without profit are optional. All of them together form a tree with the parent company at the top.

These problems are for optimization research. They are no advice about real taxes.

## Taxes

A country pays the *domestic rate* for its own profit. A dividend from country $`i`$ to country $`j`$ is taxed twice:

1. Country $`i`$ takes the *withholding tax*.
2. Country $`j`$ taxes it as foreign income. Each country has one of four rules:

| Rule | Tax in country $`j`$ |
|---|---|
| Exemption | None |
| Deduction | The foreign rate, on what is left after the withholding tax |
| Credit by source | Only what is missing until all taxes together reach the foreign rate, for each dividend |
| Worldwide credit | The same, but for all dividends together |

- **Example:** a dividend comes from a profit of 100. After the taxes in other countries, 90 arrive. The foreign rate is 30%. With an exemption, 90 are left. With a deduction, 63 are left. With a credit, 10 of the 30 are already paid, so 70 are left.
- **By source or worldwide:** a second dividend also comes from a profit of 100, but only 60 arrive. By source, 70 + 60 = 130 are left. Worldwide, 200 of profit may keep up to 140, and 90 + 60 = 150 arrive. So only 10 are missing, and 140 are left.

## Formulation

**Sets**

- $`i, j \in I`$: countries, with the target $`o \in I`$ for the parent company
- $`A`$: possible links from $`i \ne o`$ to $`j \ne i`$ (`arc` in the code)
- $`I_1, I_2, I_3, I_4`$: countries with each rule, in the order of the table (`deduction`, `by_source` and `worldwide` in the code)

**Parameters**

- $`p_i`$: own profit (`profit` in the code)
- $`d_i`$: tax rate for the own profit (`domestic_rate` in the code)
- $`f_i`$: tax rate for foreign income (`foreign_rate` in the code)
- $`w_{ij}`$: withholding tax rate (`withholding` in the code)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if country $`i`$ pays its dividend to country $`j`$ (`link` in the code)
- $`s_{ij} \ge 0`$: the profits before all taxes that this dividend comes from (`source` in the code)
- $`y_{ij} \ge 0`$: dividend (`dividend` in the code)
- $`k_{ij} \ge 0`$: part of the dividend that is left after both taxes (`kept` in the code)

**Model**

```math
\begin{aligned}
\max\quad & (1 - d_o) p_o + \sum_{j} k_{jo} \\
\text{s.t.}\quad & \sum_j x_{ij} = 1 && i \ne o,\ p_i > 0 \\
& \sum_j x_{ij} \le 1 && i \ne o,\ p_i = 0 \\
& \sum_j s_{ij} = p_i + \sum_j s_{ji} && i \ne o \\
& s_{ij} \le x_{ij} \sum_h p_h && (i,j) \in A \\
& y_{ij} \le s_{ij} && (i,j) \in A \\
& \sum_j y_{ij} \le (1 - d_i) p_i + \sum_j k_{ji} && i \ne o \\
& k_{ij} \le (1 - w_{ij}) y_{ij} && (i,j) \in A \\
& k_{ij} \le (1 - f_j) (1 - w_{ij}) y_{ij} && (i,j) \in A,\ j \in I_2 \\
& k_{ij} \le (1 - f_j) s_{ij} && (i,j) \in A,\ j \in I_3 \\
& \sum_i k_{ij} \le (1 - f_j) \sum_i s_{ij} && j \in I_4
\end{aligned}
```

- **Links:** a country with profit has exactly one owner. Other countries are optional.
- **Profits before taxes:** they move along the links and never get smaller. The credit rules need them. They also rule out circles that contain a profit, because all profits must reach the target.
- **Money:** each country pays out its own profit after taxes and what is left of the dividends it got. Paying out less is allowed but never better. With $`\le`$ instead of $`=`$, CPLEX was several times faster for `tax7` and `tax8`. A dividend is never larger than the profits it comes from, so there is no dividend without a link.
- **Taxes:** each rule only gives an upper limit for the money that is left. More money is always better, so the solver uses the limits fully, and the rules become linear.

Countries without profit could still form a circle of links. Nothing can leave it, because each country has only one link, so it has no effect on the result. The code only shows links above a country with profit.

## Run it

```bash
uv run python or_library/corporate_structuring/gamspy_model.py          # tax1, 10 countries
uv run python or_library/corporate_structuring/gamspy_model.py tax2     # 20 countries
uv run python or_library/corporate_structuring/gamspy_model.py tax5     # 50 countries
```

`tax1`, `tax2` and `tax10` fit the demo license. The others don't. No country in `tax10` has the deduction rule, so GAMSPy warns that an equation is empty.

## Results

CPLEX, GAMSPy's default solver for this model, solved all ten problems to proven optimality. The published optimal values have two decimals [1].

| Problem | Countries | With profit | Total profit | Variables | Constraints | Money received | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `tax1` | 10 | 8 | 1,022 | 324 | 328 | 647.51 | 647.51 | Published |
| `tax2` | 20 | 15 | 3,313 | 1,444 | 1,360 | 2,153.45 | 2,153.45 | Published |
| `tax3` | 30 | 26 | 6,433 | 3,364 | 3,172 | 4,329.83 | 4,329.83 | Published |
| `tax4` | 40 | 30 | 7,546 | 6,084 | 5,825 | 3,491.62 | 3,491.62 | Published |
| `tax5` | 50 | 40 | 8,679 | 9,604 | 8,708 | 5,435.79 | 5,435.79 | Published |
| `tax6` | 75 | 58 | 12,193 | 21,904 | 20,165 | 5,058.07 | 5,058.07 | Published |
| `tax7` | 100 | 82 | 18,165 | 39,204 | 36,375 | 11,872.365 | 11,872.37 | Published |
| `tax8` | 125 | 97 | 20,672 | 61,504 | 56,484 | 10,206.65 | 10,206.65 | Published |
| `tax9` | 150 | 114 | 25,389 | 88,804 | 81,576 | 16,584.32 | 16,584.32 | Published |
| `tax10` | 11 | 6 | 700 | 400 | 363 | 455.00 | 455 | Published |

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/corpinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** F. Anken and J. E. Beasley, ["Corporate structure optimisation for multinational companies"](https://doi.org/10.1016/j.omega.2011.06.003), *Omega* 40(2) (2012), 230–243.
- [1] **Tax rules and optimal values:** W. Sun, S. Feng, S. Li and Y. Yang, ["CO-Bench: Benchmarking Language Model Agents in Algorithm Search for Combinatorial Optimization"](https://doi.org/10.1609/aaai.v40i39.40596), *Proceedings of the AAAI Conference on Artificial Intelligence* 40(39) (2026), 33126–33134, with its [file for this problem](https://huggingface.co/datasets/CO-Bench/CO-Bench/blob/main/Corporate%20structuring/config.py).

The paper from 2012 isn't freely available. OR-Library only names the rules, so their exact meaning comes from CO-Bench. The formulation is our own, and it gives CO-Bench's optimal value for all ten problems. This supports our reading of the rules, except for the worldwide credit: with an exemption instead, nine of the ten optimal values stay the same, and we didn't try `tax9`. For this rule, and for the difference between a credit by source and a worldwide one, we rely on CO-Bench's description and its code that evaluates solutions.
