# Methanol to hydrocarbons

A catalyst turns methanol into hydrocarbons, such as gasoline. The amounts of three groups of substances were measured at 17 times. Find the rates of the reactions that explain these measurements best.

This is problem 13 of the COPS collection [1], with a model of the reactions by Maria [2]. According to the report, the measurements are simulated: its authors solved the equations for known rates and added random errors.

## Continuous problem

The three groups are methanol and similar molecules (oxygenates), $`y_1(t)`$, olefins, $`y_2(t)`$, and other hydrocarbons, $`y_3(t)`$. There are five unknown rates $`\theta_1, \dots, \theta_5`$. With $`q = (\theta_2 + \theta_5)\, y_1 + y_2`$, the amounts change as follows:

```math
\begin{aligned}
y_1' &= -\left( 2 \theta_2 - \frac{\theta_1 y_2}{q} + \theta_3 + \theta_4 \right) y_1 \\
y_2' &= \frac{\theta_1 y_1 (\theta_2 y_1 - y_2)}{q} + \theta_3 y_1 \\
y_3' &= \frac{\theta_1 y_1 (y_2 + \theta_5 y_1)}{q} + \theta_4 y_1
\end{aligned}
```

There are only oxygenates at time 0. The goal is to minimize the sum of the squared differences between the computed and the measured amounts.

## Formulation

The time is divided into intervals of equal length, as in the [isomerization of α-pinene](../isomerization_of_alpha_pinene/README.md), with three *collocation points* in each one. The variables are the amounts at the start of each interval and the slopes $`y_s'`$ at the collocation points. The equations above must hold at these points. The shared code in [collocation.py](../../common/collocation.py) computes the weights that turn slopes into amounts.

**Sets**

- $`i \in \{0, 1, \dots, n\}`$: time points. Interval $`i`$ lasts from point $`i`$ to point $`i + 1`$.
- $`c, d \in C`$: collocation points 1 to 3 of each interval
- $`s \in S`$: oxygenates (1), olefins (2) and others (3)
- $`r \in R`$: rates 1 to 5
- $`k \in K`$: measurements, and $`i(k)`$: the interval in which measurement $`k`$ is taken (`taken` in the code)

**Parameters**

- $`z_{ks}`$: measured amount of substance $`s`$ (`measured` in the code)
- $`a_s`$: amount of substance $`s`$ at time 0 (`at_start` in the code)
- $`w_{cd}`$, $`w_c`$, $`w_{kc}`$: weights of the slopes, for the increase from the start of the interval to collocation point $`c`$, to the end of the interval, and to measurement $`k`$ (`to_point`, `to_end` and `to_time` in the code)

**Variables**

- $`\theta_r \ge 0`$: rates of the reactions (`rate` in the code)
- $`y_{is}`$: amount of substance $`s`$ at time point $`i`$ (`amount` in the code)
- $`v_{ics}`$: slope of the amount of substance $`s`$ at collocation point $`c`$ of interval $`i`$ (`slope` in the code)

**Model**

With $`y_{ics} = y_{is} + \sum_{d \in C} w_{cd}\, v_{ids}`$, the amount at a collocation point (`inside` in the code), and $`q_{ic} = (\theta_2 + \theta_5)\, y_{ic1} + y_{ic2}`$ (`divisor` in the code):

```math
\begin{aligned}
\min \quad & \sum_{k \in K} \sum_{s \in S} \left( y_{i(k),s} + \sum_{c \in C} w_{kc}\, v_{i(k),c,s} - z_{ks} \right)^2 \\
\text{s.t.} \quad & v_{ic1} = -y_{ic1} \left( 2 \theta_2 - \frac{\theta_1 y_{ic2}}{q_{ic}} + \theta_3 + \theta_4 \right) && \forall i < n,\ c \in C \\
& v_{ic2} = y_{ic1} \left( \frac{\theta_1 (\theta_2 y_{ic1} - y_{ic2})}{q_{ic}} + \theta_3 \right) && \forall i < n,\ c \in C \\
& v_{ic3} = y_{ic1} \left( \frac{\theta_1 (y_{ic2} + \theta_5 y_{ic1})}{q_{ic}} + \theta_4 \right) && \forall i < n,\ c \in C \\
& y_{i+1,s} = y_{is} + \sum_{c \in C} w_c\, v_{ics} && \forall i < n,\ s \in S \\
& y_{0s} = a_s && \forall s \in S
\end{aligned}
```

The model is nonlinear, and the solver looks for a local optimum. It starts from rates of 1, as in the report.

## Run it

```bash
uv run python cops/methanol_to_hydrocarbons/gamspy_model.py        # 80 intervals
uv run python cops/methanol_to_hydrocarbons/gamspy_model.py 100
```

The first one fits the demo license, and the second one needs a full license.

COPS has no instance files, so there is no `instances.csv`. The measurements are in [measurements.csv](data/measurements.csv).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Intervals | Variables | Constraints | Squared error | Reference value | Type |
|---|---|---|---|---|---|
| 80 | 968 | 960 | 0.00902229 | 0.00902229 [1] | Published |
| 100 | 1,208 | 1,200 | 0.00902229 | 0.00902229 [1] | Published |
| 200 | 2,408 | 2,400 | 0.00902229 | 0.00902229 [1] | Published |

The report has results for 100, 200 and 400 intervals, with the same value for all of them. 80 intervals are enough to reach it too.

The rates are 1.78, 2.17, 1.86, 1.80 and 0. According to the report, the measurements were simulated with 2.69, 0.5, 3.02, 0.5 and 0.5. These rates don't fit the measurements, though: they give a squared error of 2.61. So the measurements were probably simulated with other rates or other equations. This doesn't matter for the benchmark, because the measurements and the equations are the same as in the report's results.

The test follows the reactions with another method (Runge-Kutta) and gets the same error. It also checks that the error gets larger if one of the rates is changed a little.

## Source

- **Problem:** COPS 3.0 [1].
- **Measurements:** copied from [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl), under the [MIT license](DATA_LICENSE).

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 13 and Table 13.2.
2. G. Maria, "An adaptive strategy for solving kinetic model concomitant estimation-reduction problems", *Canadian Journal of Chemical Engineering* 67 (1989), 825.
