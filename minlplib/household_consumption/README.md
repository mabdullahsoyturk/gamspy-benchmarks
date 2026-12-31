# Household consumption and work

A household plans three periods. In each one it decides how many hours to work, how much to buy, and how much of its wealth to keep as money or as assets that earn interest. It likes both goods and free time, and wants the highest utility over all periods.

This is the instance `hhfair` of MINLPLib [1]. The model is from a book by Fair [2].

## Formulation

**Sets**

- $`t \in \{1, \dots, T\}`$: periods, and $`t = 0`$ is the time before the first one

**Parameters**

- $`H`$: hours in a period, and $`\bar{L}`$: most hours of work (`hours` and `work_max` in the code)
- $`w`$: pay for an hour of work (`wage`)
- $`p`$: price of goods (`price`)
- $`r`$: interest rate (`interest`)
- $`\tau`$: income tax rate (`tax`), and $`g = 0`$: money that the state pays (`transfer`)
- $`A_0`$, $`M_0`$: assets and money at the start (`first_assets` and `first_money`)
- $`W`$: wealth that must be left at the end (`last_wealth`)
- $`\alpha`$: weight of goods compared with free time (`consumption_weight`)
- $`\kappa = 0.5`$: exponent in the utility (`exponent`), which says how easily goods replace free time
- $`\lambda`$: weight of a period compared with the one before (`discount`)
- $`\gamma_1`$: part of the spending that must be held as money (`money_share`)
- $`\gamma_2`$: hours that are lost if only one more unit of money is held (`money_hours`)

**Variables**, all nonnegative

- $`c_t`$: goods bought (`consumption`)
- $`l_t`$: hours of work (`work`)
- $`n_t`$: hours spent on managing money (`errands`)
- $`a_t`$, $`m_t`$: assets and money at the end of period $`t`$ (`assets` and `money`)
- $`u_t`$: utility of period $`t`$ (`utility`)

**Model**

```math
\begin{aligned}
\max \quad & \prod_{t=1}^{T} u_t^{\lambda^{t-1}} \\
\text{s.t.} \quad & u_t = \frac{1}{100} \left( \alpha c_t^{\kappa} + (1 - \alpha) (H - l_t - n_t)^{\kappa} \right)^{1/\kappa} && \forall t \ge 1 \\
& n_t \left( m_t - \gamma_1 p c_t \right) = \gamma_2 && \forall t \ge 1 \\
& a_t + m_t + p c_t = a_{t-1} + m_{t-1} + (1 - \tau)(w l_t + r a_t) + g && \forall t \ge 1 \\
& a_T + m_T = W \\
& l_t \le \bar{L}, \quad a_0 = A_0, \quad m_0 = M_0
\end{aligned}
```

The constraints say, in order:

1. The utility comes from goods and free time, which can partly replace each other.
2. A household with little money at hand spends more time on managing it. This is why it keeps money, although only assets earn interest.
3. All income after taxes is spent or saved. As in the source, a period pays interest on the assets at its end.
4. The wealth at the end has a given value.

The code also has small lower limits that keep the powers and products defined, such as at least one hour of free time. The source has stricter limits for some variables, and it allows debt. Neither makes a difference for the solution.

The model is nonconvex, and the solver looks for a local optimum.

## Run it

```bash
uv run python minlplib/household_consumption/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Utility | Reference value | Type |
|---|---|---|---|---|---|
| `hhfair` | 20 | 13 | 87.159 | 87.159 [1] | Published |

Two of the variables are the fixed assets and money at the start. MINLPLib minimizes the negative of the objective, so its value is -87.159. Two global solvers report there that it is optimal. MINLPLib asks for three before it counts an instance as solved.

All three periods are the same: the household works the most hours allowed, 400, buys 376 units of goods and keeps its wealth.

## Source

- **Problem:** Fair [2], chapter 3. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`hhfair`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_hhfair.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here.

References:

1. MINLPLib, instance [`hhfair`](https://www.minlplib.org/hhfair.html).
2. R. Fair, *Specification, Estimation, and Analysis of Macroeconomic Models*, Harvard University Press, Cambridge, Massachusetts (1984).
