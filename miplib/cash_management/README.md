# Cash management for cash machines

A bank must decide how much cash to bring to each of its cash machines on each day. It has a forecast of the cash that a machine needs. The forecast has three multipliers for each machine, and the bank chooses them so that the difference between the delivered and the withdrawn cash is as small as possible. There is a budget for each day, and a machine can get less cash than it needs only on a limited number of days.

M. Galati describes this problem of a real bank in his thesis [1]. The bank's data is secret, so the instances have random numbers of a similar size. The problem is also an example of Dip, a program for decomposition methods [2], and the instance `atm20-100` of MIPLIB [3].

## Formulation

**Sets**

- $`A`$: machines
- $`D`$: days
- $`S = \{0, \ldots, 10\}`$: steps for the first multiplier

**Parameters**

- $`c^x_{ad}`$, $`c^y_{ad}`$, $`c^{xy}_{ad}`$, $`c^u_{ad}`$, $`c^0_{ad}`$: coefficients of the forecast (`c_x`, `c_y`, `c_xy`, `c_u`, `constant`)
- $`w_{ad}`$: largest possible shortage (`largest_shortage`)
- $`B_d`$: budget of the day for the delivered cash minus the withdrawn cash of all machines (`budget`)
- $`K_a`$: number of days with a shortage that the machine can have (`most_shortages`)

**Variables**

- $`x_{as} \in \{0, 1\}`$: 1 if the first multiplier of the machine is $`s/10`$ (`choose`)
- $`y_a \in [0, 1]`$ and $`u_a \ge 0`$: the other two multipliers
- $`z_{as} \ge 0`$: equal to $`y_a`$ for the chosen step, and 0 for all others (`chosen_y`)
- $`f^+_{ad} \ge 0`$ and $`f^-_{ad} \ge 0`$: cash that is too much or missing (`surplus`, `shortage`)
- $`v_{ad} \in \{0, 1\}`$: 1 if the machine can have a shortage on the day (`short`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{a,d} \left( f^+_{ad} + f^-_{ad} \right) \\
\text{s.t.} \quad & f^+_{ad} - f^-_{ad} = c^x_{ad} \sum_{s} \tfrac{s}{10} x_{as} + c^y_{ad} y_a + c^{xy}_{ad} \sum_{s} \tfrac{s}{10} z_{as} + c^u_{ad} u_a + c^0_{ad} && \forall a, d \\
& \sum_{s} x_{as} = 1 && \forall a \\
& \sum_{s} z_{as} = y_a && \forall a \\
& z_{as} \le x_{as} && \forall a, s \\
& f^-_{ad} \le w_{ad} v_{ad} && \forall a, d \\
& \sum_{d} v_{ad} \le K_a && \forall a \\
& \sum_{a} \left( f^+_{ad} - f^-_{ad} \right) \le B_d && \forall d
\end{aligned}
```

The forecast has the product of the first two multipliers. If both could have any value, the model would not be linear. So the thesis only allows multiples of 0.1 for the first one. Then the product is linear, with the variables $`z_{as}`$.

The next constraints choose one step and set $`z_{as}`$. After them come the largest shortage, the number of days with a shortage, and the budget.

## Solving it by machine

Only the budget connects the machines. The small instance is easy, but for `atm20-100` CPLEX found no solution in a minute. So the code can also use column generation, as in the thesis:

1. Find the best plan for each machine alone, with a price for cash on each day. In the first round, cash is free.
2. A small linear model, the master problem, mixes all known plans of each machine, so that the budget is met at the lowest cost. It can also go over the budget, but each unit costs 100. The dual values of the budget are the prices for the next round.
3. Each round also gives a lower bound for the whole problem: the sum of the best values of all machines, minus the value of the budget at the current prices. Stop when the cost of the master problem is at most 0.05% above the best bound, or after 30 rounds.
4. Choose one plan for each machine. Then solve the full model, but only with the steps and the days with shortages of these plans and of the plans in the last mixture. This model has to meet the budget.

The last step doesn't prove that the solution is optimal. The lower bound shows how good it is.

## Run it

```bash
uv run python miplib/cash_management/gamspy_model.py                      # 5_25_1, one model
uv run python miplib/cash_management/gamspy_model.py 5_25_1 by_machine
uv run python miplib/cash_management/gamspy_model.py 20_100_1 by_machine  # atm20-100
```

A name has the number of machines, the number of days and a counter. The code downloads all instances except `5_25_1` when they are first used. `20_100_1` needs a full license.

## Results

CPLEX solved all models. It proved the result of the one model. The method by machine doesn't prove its result, but it gives a lower bound.

| Instance | Method | Variables | Constraints | Difference | Lower bound | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `5_25_1` | One model | 495 | 345 | 140,606.91 | 140,606.91 | 140,606.91 [2] | Published |
| `5_25_1` | By machine | 495 | 345 | 140,606.91 | 140,481.25 | 140,606.91 [2] | Published |
| `20_100_1` (`atm20-100`) | By machine | 6,480 | 4,380 | 2,463,561.01 | 2,462,945.17 | 2,463,621.58 [3] | Published |

For `atm20-100`, our solution is 0.002% better than the published one.

## Source

- **Problem:** section 5.2 of the thesis [1]. The instances and the source code of Dip [2] are a bit different from the thesis, and so is MIPLIB's file. We follow them:
  - The budget is a limit for the delivered cash minus the withdrawn cash. In the thesis, it is a limit for the delivered cash.
  - The forecast has its own constant. In the thesis, the constant is $`-w_{ad}`$.
  - The steps start with 0. The thesis has 10 steps without 0, and at most one of them is chosen.
  - Dip and MIPLIB have the limit 1,000 for $`u_a`$. We left it out, because $`u_a`$ is about 1 or smaller.
- **Data:** `atm_5_25_1.dat` is in the [data](data/) folder. It is from Dip [2], which has the [Eclipse Public License 2.0](DATA_LICENSE). All other instances are from [DecompLib](https://github.com/tkralphs/DecompLib/tree/master/atm), which states no license. [instances.csv](instances.csv) has the links.

References:

1. M. V. Galati, [*Decomposition Methods for Integer Linear Programming*](https://coral.ise.lehigh.edu/~ted/files/papers/MatthewGalatiDissertation09.pdf), PhD thesis, Lehigh University, 2010.
2. M. Galati, T. Ralphs and J. Wang, [Dip](https://github.com/coin-or/Dip/tree/stable/0.95/Dip/examples/ATM), COIN-OR. The value of `5_25_1` is in [`atm_cpx11.3600.txt`](https://github.com/coin-or/Dip/blob/stable/0.95/Dip/data/ATM/results/atm_cpx11.3600.txt).
3. MIPLIB 2017, instance [`atm20-100`](https://miplib.zib.de/instance_details_atm20-100.html).
