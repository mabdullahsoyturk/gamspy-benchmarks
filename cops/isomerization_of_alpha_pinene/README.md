# Isomerization of α-pinene

When α-pinene, a part of turpentine, is heated, it turns into other substances, which react further. Their amounts were measured eight times during an experiment. Find the speeds of the reactions that explain these measurements best.

This is problem 5 of the COPS collection [1], with measurements from Box et al. [2].

## Continuous problem

There are five substances and five reactions. Each reaction turns one substance into another one, at a speed that is proportional to the amount that is there:

| Reaction | From | To |
|---|---|---|
| 1 | α-pinene | dipentene |
| 2 | α-pinene | allo-ocimene |
| 3 | allo-ocimene | pyronene |
| 4 | allo-ocimene | dimer |
| 5 | dimer | allo-ocimene |

Let $`y_s(t)`$ be the amount of substance $`s`$ at time $`t`$, and $`\theta_r`$ the rate of reaction $`r`$. The amounts at time 0 are known. They change as follows:

```math
y_s'(t) = \sum_{r \text{ into } s} \theta_r\, y_{\text{from}(r)}(t) - \sum_{r \text{ from } s} \theta_r\, y_s(t)
```

The goal is to minimize the sum of the squared differences between these amounts and the measured ones.

## Formulation

A solver can't work with functions directly, so the time is divided into intervals of equal length. In each one, three *collocation points* are chosen. The variables are the amounts at the start of each interval and the slopes $`y_s'`$ at the collocation points. The slope between these points is a polynomial, so integrating it gives a weighted sum of the slopes. The equation above must hold at every collocation point. The shared code in [collocation.py](../../common/collocation.py) chooses the points and computes the weights.

**Sets**

- $`i \in \{0, 1, \dots, n\}`$: time points. Interval $`i`$ lasts from point $`i`$ to point $`i + 1`$.
- $`c, d \in C`$: collocation points 1, 2 and 3 of each interval
- $`s, s' \in S`$: substances
- $`r \in R`$: reactions, and $`(r, s, s') \in U`$: reaction $`r`$ turns $`s`$ into $`s'`$ (`turns` in the code)
- $`k \in K`$: measurements, and $`i(k)`$: the interval in which measurement $`k`$ is taken (`taken` in the code)

**Parameters**

- $`z_{ks}`$: measured amount of substance $`s`$ (`measured` in the code)
- $`a_s`$: amount of substance $`s`$ at time 0 (`at_start` in the code)
- $`w_{cd}`$, $`w_c`$, $`w_{kc}`$: weights of the slopes, for the increase from the start of the interval to collocation point $`c`$, to the end of the interval, and to measurement $`k`$ (`to_point`, `to_end` and `to_time` in the code)

**Variables**

- $`\theta_r \ge 0`$: rate of reaction $`r`$, per minute (`rate` in the code)
- $`y_{is}`$: amount of substance $`s`$ at time point $`i`$ (`amount` in the code)
- $`v_{ics}`$: slope of the amount of substance $`s`$ at collocation point $`c`$ of interval $`i`$ (`slope` in the code)

**Model**

With $`y_{ics} = y_{is} + \sum_{d \in C} w_{cd}\, v_{ids}`$, the amount at a collocation point:

```math
\begin{aligned}
\min \quad & \sum_{k \in K} \sum_{s \in S} \left( y_{i(k),s} + \sum_{c \in C} w_{kc}\, v_{i(k),c,s} - z_{ks} \right)^2 \\
\text{s.t.} \quad & v_{ics} = \sum_{(r, s', s) \in U} \theta_r\, y_{ics'} - \sum_{(r, s, s') \in U} \theta_r\, y_{ics} && \forall i < n,\ c \in C,\ s \in S \\
& y_{i+1,s} = y_{is} + \sum_{c \in C} w_c\, v_{ics} && \forall i < n,\ s \in S \\
& y_{0s} = a_s && \forall s \in S
\end{aligned}
```

The report describes the polynomials with other variables. The polynomials and collocation points are the same, and so is the optimal value.

The model is nonlinear, because rates are multiplied by amounts, and the solver looks for a local optimum.

## Run it

```bash
uv run python cops/isomerization_of_alpha_pinene/gamspy_model.py        # 40 intervals
uv run python cops/isomerization_of_alpha_pinene/gamspy_model.py 100
```

The first one fits the demo license, and the second one needs a full license.

COPS has no instance files, so there is no `instances.csv`. The measurements are in [measurements.csv](data/measurements.csv).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Intervals | Variables | Constraints | Squared error | Reference value | Type |
|---|---|---|---|---|---|
| 40 | 810 | 800 | 19.8723 | 19.8721 [1] | Published |
| 100 | 2,010 | 2,000 | 19.8722 | 19.8721 [1] | Published |
| 200 | 4,010 | 4,000 | 19.8722 | 19.8721 [1] | Published |

The report has results for 100, 200 and 400 intervals, with the same value for all of them. It seems to cut off the last digits instead of rounding, because our value is 19.87217. Fewer intervals are enough to come very close to it. All differences are far below the relative tolerance of 0.0001 that the test uses.

For fixed rates, the equation of the continuous problem has an exact solution. The test uses it to compute the error again without any intervals. It also checks that the error gets larger if one of the rates is changed by 1%.

## Source

- **Problem:** COPS 3.0 [1].
- **Measurements:** copied from [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl), under the [MIT license](DATA_LICENSE). They come from Box et al. [2].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 5 and Table 5.2.
2. G. E. P. Box, W. G. Hunter, J. F. MacGregor and J. Erjavec, "Some problems associated with the analysis of multiresponse data", *Technometrics* 15 (1973), 33–51.
