# Marine population dynamics

A marine animal goes through eight stages of life, from larva to adult. The number of animals in each stage was counted 21 times. Find how fast the animals grow into the next stage and how fast they die, so that the counts are explained as well as possible.

This is problem 6 of the COPS collection [1]. It is based on work by Rothschild et al. [2], and the counts are simulated.

## Continuous problem

Let $`y_s(t)`$ be the number of animals in stage $`s`$ at time $`t`$. In each stage, a part of the animals moves on to the next one, at the rate $`g_s`$, and a part dies, at the rate $`m_s`$. No stage is skipped, and there is no stage after the last one, so its growth rate is 0. The numbers change as follows:

```math
y_s'(t) = g_{s-1}\, y_{s-1}(t) - (m_s + g_s)\, y_s(t)
```

The first stage only gets smaller, because new animals aren't part of the model.

The goal is to minimize the sum of the squared differences between these numbers and the counts. The first count can be wrong like all others, so the numbers at time 0 are unknown too.

## Formulation

The time is divided into intervals of equal length, as in the [isomerization of α-pinene](../isomerization_of_alpha_pinene/README.md), but with only one *collocation point* in the middle of each interval. This is what the report uses. The variables are the number of animals at the start of each interval and the slopes $`y_s'`$ at the collocation points. The equation above must hold at each of these points. The shared code in [collocation.py](../../common/collocation.py) computes the weights that turn slopes into numbers of animals.

**Sets**

- $`i \in \{0, 1, \dots, n\}`$: time points. Interval $`i`$ lasts from point $`i`$ to point $`i + 1`$.
- $`c, d \in C`$: collocation points of each interval. Here there is only one.
- $`s \in S`$: stages 1 to 8
- $`k \in K`$: measurements, and $`i(k)`$: the interval in which measurement $`k`$ is taken (`taken` in the code)

**Parameters**

- $`z_{ks}`$: number of animals counted in stage $`s`$ (`measured` in the code)
- $`w_{cd}`$, $`w_c`$, $`w_{kc}`$: weights of the slopes, for the increase from the start of the interval to collocation point $`c`$, to the end of the interval, and to measurement $`k`$ (`to_point`, `to_end` and `to_time` in the code)

**Variables**

- $`g_s \ge 0`$: rate at which animals grow into the next stage (`growth` in the code)
- $`m_s \ge 0`$: rate at which animals die (`death` in the code)
- $`y_{is}`$: animals in stage $`s`$ at time point $`i`$ (`animals` in the code)
- $`v_{ics}`$: slope of the number of animals in stage $`s`$ at collocation point $`c`$ of interval $`i`$ (`slope` in the code)

**Model**

With $`y_{ics} = y_{is} + \sum_{d \in C} w_{cd}\, v_{ids}`$, the number of animals at a collocation point, and $`g_0 = 0`$:

```math
\begin{aligned}
\min \quad & \sum_{k \in K} \sum_{s \in S} \left( y_{i(k),s} + \sum_{c \in C} w_{kc}\, v_{i(k),c,s} - z_{ks} \right)^2 \\
\text{s.t.} \quad & v_{ics} = g_{s-1}\, y_{i,c,s-1} - (m_s + g_s)\, y_{ics} && \forall i < n,\ c \in C,\ s \in S \\
& y_{i+1,s} = y_{is} + \sum_{c \in C} w_c\, v_{ics} && \forall i < n,\ s \in S \\
& g_8 = 0
\end{aligned}
```

The model is nonlinear, because rates are multiplied by numbers of animals, and the solver looks for a local optimum. There are also much worse ones: from one random starting point, the solver stopped at a squared error of 271,971,681.

## Run it

```bash
uv run python cops/marine_population_dynamics/gamspy_model.py        # 60 intervals
uv run python cops/marine_population_dynamics/gamspy_model.py 100
```

The first one fits the demo license, and the second one needs a full license.

COPS has no instance files, so there is no `instances.csv`. The counts are in [measurements.csv](data/measurements.csv).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Intervals | Variables | Constraints | Squared error | Reference value | Type |
|---|---|---|---|---|---|
| 60 | 984 | 960 | 19,745,853 | 19,746,200 [1] | Published |
| 100 | 1,624 | 1,600 | 19,746,263 | 19,746,200 [1] | Published |
| 200 | 3,224 | 3,200 | 19,746,461 | 19,746,400 [1] | Published |

The report has results for 100, 200 and 400 intervals, with six digits, and it seems to cut off the others instead of rounding. For 60 intervals, we compare with its value for 100. The difference is about 2 parts in 100,000, which is within the relative tolerance of 0.0001 that the test uses.

For fixed rates and numbers at time 0, the equation of the continuous problem has an exact solution. The test uses it to compute the error again without any intervals.

## Source

- **Problem:** COPS 3.0 [1].
- **Counts:** copied from [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl), under the [MIT license](DATA_LICENSE).

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 6 and Table 6.2.
2. B. J. Rothschild, A. F. Sharov, A. J. Kearsley and A. S. Bondarenko, "Estimating growth and mortality in stage-structured populations", *Journal of Plankton Research* 19 (1997), 1913–1928.
