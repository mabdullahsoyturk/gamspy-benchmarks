# Catalytic cracking of gas oil

In a refinery, a catalyst breaks gas oil down into gasoline and other products. The gasoline then breaks down further. The amounts of gas oil and gasoline were measured at 21 times. Find the rates of the reactions that explain these measurements best.

This is problem 12 of the COPS collection [1], which is based on Tjoa and Biegler [2]. The measurements are simulated: the authors of the report solved the equations below for known rates and added random errors.

## Continuous problem

Let $`y_1(t)`$ be the amount of gas oil and $`y_2(t)`$ the amount of gasoline at time $`t`$. Gas oil turns into gasoline at the rate $`\theta_1`$ and into other products at the rate $`\theta_3`$. Gasoline turns into other products at the rate $`\theta_2`$. The speed of both reactions of gas oil grows with the square of its amount:

```math
\begin{aligned}
y_1' &= -(\theta_1 + \theta_3)\, y_1^2 \\
y_2' &= \theta_1 y_1^2 - \theta_2 y_2
\end{aligned}
```

There is only gas oil at time 0. The goal is to minimize the sum of the squared differences between the computed and the measured amounts.

## Formulation

The time is divided into intervals of equal length, as in the [isomerization of α-pinene](../isomerization_of_alpha_pinene/README.md), with four *collocation points* in each one. The variables are the amounts at the start of each interval and the slopes $`y_s'`$ at the collocation points. The equations above must hold at these points. The shared code in [collocation.py](../../common/collocation.py) computes the weights that turn slopes into amounts.

**Sets**

- $`i \in \{0, 1, \dots, n\}`$: time points. Interval $`i`$ lasts from point $`i`$ to point $`i + 1`$.
- $`c, d \in C`$: collocation points 1 to 4 of each interval
- $`s \in S`$: gas oil (1) and gasoline (2)
- $`r \in R`$: reactions 1, 2 and 3 (`to gasoline`, `from gasoline` and `to other` in the code)
- $`k \in K`$: measurements, and $`i(k)`$: the interval in which measurement $`k`$ is taken (`taken` in the code)

**Parameters**

- $`z_{ks}`$: measured amount of substance $`s`$ (`measured` in the code)
- $`a_s`$: amount of substance $`s`$ at time 0 (`at_start` in the code)
- $`w_{cd}`$, $`w_c`$, $`w_{kc}`$: weights of the slopes, for the increase from the start of the interval to collocation point $`c`$, to the end of the interval, and to measurement $`k`$ (`to_point`, `to_end` and `to_time` in the code)

**Variables**

- $`\theta_r \ge 0`$: rate of reaction $`r`$ (`rate` in the code)
- $`y_{is}`$: amount of substance $`s`$ at time point $`i`$ (`amount` in the code)
- $`v_{ics}`$: slope of the amount of substance $`s`$ at collocation point $`c`$ of interval $`i`$ (`slope` in the code)

**Model**

With $`y_{ics} = y_{is} + \sum_{d \in C} w_{cd}\, v_{ids}`$, the amount at a collocation point (`inside` in the code):

```math
\begin{aligned}
\min \quad & \sum_{k \in K} \sum_{s \in S} \left( y_{i(k),s} + \sum_{c \in C} w_{kc}\, v_{i(k),c,s} - z_{ks} \right)^2 \\
\text{s.t.} \quad & v_{ic1} = -(\theta_1 + \theta_3)\, y_{ic1}^2 && \forall i < n,\ c \in C \\
& v_{ic2} = \theta_1 y_{ic1}^2 - \theta_2 y_{ic2} && \forall i < n,\ c \in C \\
& y_{i+1,s} = y_{is} + \sum_{c \in C} w_c\, v_{ics} && \forall i < n,\ s \in S \\
& y_{0s} = a_s && \forall s \in S
\end{aligned}
```

The model is nonlinear, and the solver looks for a local optimum.

## Run it

```bash
uv run python cops/catalytic_cracking_of_gas_oil/gamspy_model.py        # 80 intervals
uv run python cops/catalytic_cracking_of_gas_oil/gamspy_model.py 100
```

The first one fits the demo license, and the second one needs a full license.

COPS has no instance files, so there is no `instances.csv`. The measurements are in [measurements.csv](data/measurements.csv).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Intervals | Variables | Constraints | Squared error | Reference value | Type |
|---|---|---|---|---|---|
| 80 | 805 | 800 | 0.00523659 | 0.00523659 [1] | Published |
| 100 | 1,005 | 1,000 | 0.00523659 | 0.00523659 [1] | Published |
| 200 | 2,005 | 2,000 | 0.00523660 | 0.00523659 [1] | Published |

The report has results for 100, 200 and 400 intervals, with the same value for all of them. 80 intervals are enough to reach it too.

The rates are 11.8, 8.34 and 1.00. The measurements were simulated with 12, 8 and 2. Because of the random errors, these rates fit the measurements less well, with a squared error of 0.0101.

The test follows the reactions with another method (Runge-Kutta) and gets the same error. It also checks that the error gets larger if one of the rates is changed by 1%.

## Source

- **Problem:** COPS 3.0 [1].
- **Measurements:** copied from [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl), under the [MIT license](DATA_LICENSE).

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 12 and Table 12.2.
2. I.-B. Tjoa and L. T. Biegler, "Simultaneous solution and optimization strategies for parameter estimation of differential-algebraic equation systems", *Industrial & Engineering Chemistry Research* 30 (1991), 376–385.
