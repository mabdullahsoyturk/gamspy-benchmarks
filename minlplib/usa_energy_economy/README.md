# Energy and economy of the USA

The production of a country needs capital, labor and energy. What it makes is consumed, invested or spent on energy, and energy becomes more expensive over time. Decide for each period from 1990 to 2030 how much to consume and invest and how much electricity and other energy to use, so that the consumption gives the largest utility.

This is the problem of the instance `etamac` of MINLPLib [1]. It is the model ETA-MACRO by Manne [2].

## Formulation

**Sets**

- $`t \in T = \{0, 1, \ldots, n\}`$: base year 1985 and the periods of 5 years after it

**Parameters**

- $`\rho = 1 - 1 / \sigma`$, where $`\sigma`$ is the elasticity between capital with labor and energy (`elasticity`)
- $`\alpha, \beta`$: share of capital in capital and labor, and share of electricity in the energy (`capital_share`, `electricity_share`)
- $`A, B`$: weights of capital with labor and of energy in the production (`capital_weight`, `energy_weight`)
- $`\lambda`$: part of the old capital and production that is left after a period (`left`)
- $`\kappa`$: capital from an investment that starts at 1 and grows during a period (`investment_effect`)
- $`l_t`$: new labor, which isn't tied to the old capital (`new_labor`)
- $`p_t, p'_t`$: prices of electricity and of other energy (`electricity_price`, `other_energy_price`)
- $`w_t`$: weight of the consumption (`weight`)
- $`g, d`$: growth of the labor and part of the capital that is lost in a year (`labor_growth`, and 1 minus `remaining`)

**Variables**

- $`k_t, y_t, e_t, f_t`$: capital, output, electricity and other energy (`capital`, `output`, `electricity`, `other_energy`)
- $`k'_t, y'_t, e'_t, f'_t`$: the new part of them (`new_capital`, `new_output`, `new_electricity`, `new_other_energy`)
- $`c_t, i_t`$: consumption and investment (`consumption`, `investment`)

The values of the base year are fixed, and $`k_t, y_t, e_t, f_t, c_t, i_t`$ can't drop below them. New output, electricity and other energy are at least 30% of what they would be if everything grew with the labor. New capital is at least $`0.3 \, \kappa \, i_0`$, which is 30% of what the investment of the base year gives.

**Model**

```math
\begin{aligned}
\max \quad & \sum_{t = 1}^n w_t \ln c_t \\
\text{s.t.} \quad & k'_t = \kappa \, i_{t - 1} && \forall t \ge 1 & (1) \\
& k_t = \lambda k_{t - 1} + k'_t && \forall t \ge 1 & (2) \\
& y_t = \lambda y_{t - 1} + y'_t && \forall t \ge 1 & (3) \\
& e_t = \lambda e_{t - 1} + e'_t && \forall t \ge 1 & (4) \\
& f_t = \lambda f_{t - 1} + f'_t && \forall t \ge 1 & (5) \\
& y'_t = \left( A \left( {k'_t}^{\alpha} \, l_t^{1 - \alpha} \right)^{\rho} + B \left( {e'_t}^{\beta} \, {f'_t}^{1 - \beta} \right)^{\rho} \right)^{1 / \rho} && \forall t \ge 1 & (6) \\
& y_t = c_t + i_t + \frac{p_t e_t + p'_t f_t}{1000} && \forall t \ge 1 & (7) \\
& i_n \ge (g + d) k_n && & (8)
\end{aligned}
```

The objective is the utility. More consumption always helps, but less and less, and later consumption counts less.

1. The investments of a period are the new capital of the next one.
2. A part of the old capital is lost, and the new one is added.
3. The same holds for the output,
4. the electricity
5. and the other energy. Old capital keeps the energy use that it was built for.
6. New capital, labor and energy make the new output. They can only partly replace each other.
7. The output is consumed, invested or spent on energy.
8. The capital keeps growing after the last period. Without this constraint, it would be better to stop investing at the end.

**Parameters that are computed**

The labor grows by 3% in a year, the price of electricity by 1% and the price of other energy by 2%. With $`h`$ years since 1985, the weight is $`w_t = 0.96^h`$. The last period stands for all years after it, so its weight is divided by $`1 - 0.96`$. The factor is $`\kappa = \sum_{s = 0}^{4} 0.96^s \cdot 1.03^{4 - s}`$, because the investments also grow during a period.

The weights $`A`$ and $`B`$ are fitted so that the production function gives the output of the base year, and so that another unit of other energy is worth its reference price of 3 dollars for a million BTU.

**A local optimum is enough**

Every local optimum of this model is also a global one. The production function is concave. If (6) had $`\le`$ instead of $`=`$, the model would be convex, and a mix of a solution with a better one would be better too. In such a mix, $`y'_t`$ can be raised until (6) holds with equality, and the additional output can be consumed. So close to every solution that isn't optimal, there is a better one.

**Difference from the source**

The source has separate equations for the first period. Here, the base year is a period with fixed values, so all periods have the same equations. The cost of the energy is an expression.

## Run it

```bash
uv run python minlplib/usa_energy_economy/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, solved it.

| Instance | Variables | Constraints | Utility | Reference value | Type | Status |
|---|---|---|---|---|---|---|
| `etamac` | 95 | 64 | 15.294676 | 15.294676 | Published | Locally optimal, which is enough here |

MINLPLib minimizes, so it has the value with a negative sign. None of the solvers there closed the gap: the best bound is 15.405671.

| | 1985 | 2000 | 2015 | 2030 |
|---|---|---|---|---|
| Consumption (trillion dollars) | 3.200 | 4.733 | 6.934 | 10.973 |
| Investment (trillion dollars) | 0.700 | 1.075 | 2.023 | 3.150 |
| Electricity (trillion kWh) | 2.500 | 3.255 | 4.731 | 7.366 |
| Other energy (quadrillion BTU) | 50.000 | 57.614 | 72.697 | 103.233 |

The output grows by a factor of 3.7 until 2030, but the use of other energy, which has the fastest growing price, only doubles.

## Source

- **Problem:** Manne [2]. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`etamac`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_etamac.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`etamac`](https://www.minlplib.org/etamac.html).
2. A. S. Manne, "ETA-MACRO: A Model of Energy-Economy Interactions", in C. J. Hitch (ed.), *Modeling Energy-Economy Interactions: Five Approaches*, Resources for the Future, Washington, DC (1977).
