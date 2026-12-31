# Flow in a channel

A fluid is injected through a wall of a long channel. Find how it flows between this wall and the opposite one.

This is problem 7 of the COPS collection [1]. There is nothing to optimize: the task is to solve a differential equation whose conditions are partly at the start and partly at the end. Problems like this are part of many optimization problems.

## Continuous problem

Let $`t`$ be the position between the two walls, from 0 to 1. The unknown function $`u(t)`$ is called the potential, and its slope $`u'(t)`$ is the velocity of the fluid along the channel. It solves this equation:

```math
\begin{aligned}
& u'''' = R \left( u' u'' - u u''' \right) \\
& u(0) = 0, \quad u(1) = 1, \quad u'(0) = u'(1) = 0
\end{aligned}
```

$`R`$ is the Reynolds number. The larger it is, the more the inertia of the fluid matters, and the harder the problem gets.

## Formulation

An equation with a fourth derivative is the same as four equations with first derivatives. With $`y_0 = u`$ and $`y_1, y_2, y_3`$ for its first three derivatives:

```math
y_0' = y_1, \quad y_1' = y_2, \quad y_2' = y_3, \quad y_3' = R \left( y_1 y_2 - y_0 y_3 \right)
```

These are solved by collocation, as in the [isomerization of α-pinene](../isomerization_of_alpha_pinene/README.md). The channel is divided into intervals of equal width, with four *collocation points* in each one, as in the report. The variables are the values $`y_n`$ at the start of each interval and their slopes at the collocation points. The equations must hold at these points. The shared code in [collocation.py](../../common/collocation.py) computes the weights that turn slopes into values.

**Sets**

- $`i \in \{0, 1, \dots, m\}`$: grid points. Interval $`i`$ lasts from point $`i`$ to point $`i + 1`$.
- $`c, d \in C`$: collocation points 1 to 4 of each interval
- $`n \in \{0, 1, 2, 3\}`$: the potential and its first three derivatives

**Parameters**

- $`R`$: Reynolds number (`reynolds` in the code)
- $`w_{cd}`$, $`w_c`$: weights of the slopes, for the increase from the start of the interval to collocation point $`c`$ and to the end of the interval (`to_point` and `to_end` in the code)

**Variables**

- $`y_{in}`$: derivative $`n`$ of the potential at grid point $`i`$ (`flow` in the code)
- $`v_{icn}`$: slope of derivative $`n`$ at collocation point $`c`$ of interval $`i`$ (`slope` in the code)

**Model**

With $`y_{icn} = y_{in} + \sum_{d \in C} w_{cd}\, v_{idn}`$, the value at a collocation point (`inside` in the code):

```math
\begin{aligned}
& v_{icn} = y_{i,c,n+1} && \forall i < m,\ c \in C,\ n < 3 \\
& v_{ic3} = R \left( y_{ic1}\, y_{ic2} - y_{ic0}\, y_{ic3} \right) && \forall i < m,\ c \in C \\
& y_{i+1,n} = y_{in} + \sum_{c \in C} w_c\, v_{icn} && \forall i < m,\ n = 0, \dots, 3 \\
& y_{00} = 0, \quad y_{m0} = 1, \quad y_{01} = y_{m1} = 0
\end{aligned}
```

There are as many equations as unknown variables, so this is a constrained nonlinear system (CNS), a model type without an objective. The report uses a constant objective instead. It also keeps the fourth derivative in one equation and uses the same polynomial for $`u`$ and its derivatives. This needs fewer variables and is a slightly different approximation of the same equation, but the version above is easier to read.

The solver starts from $`u = 3t^2 - 2t^3`$, as in the report. This is the solution for $`R = 0`$. The slopes start at 0.

## Run it

```bash
uv run python cops/flow_in_a_channel/gamspy_model.py            # 40 intervals, Reynolds number 10
uv run python cops/flow_in_a_channel/gamspy_model.py 40 100
uv run python cops/flow_in_a_channel/gamspy_model.py 200 1000   # needs a full license
```

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`.

## Results

PATH, GAMSPy's default solver for this model, solved every case below. The number of variables includes the four that are fixed.

| Intervals | Reynolds number | Variables | Constraints | Potential in the middle | Start values $`u''(0)`$ and $`u'''(0)`$ |
|---|---|---|---|---|---|
| 40 | 10 | 804 | 800 | 0.596747 | 10.0368 and -38.1024 |
| 40 | 100 | 804 | 800 | 0.675810 | 26.2372 and -276.063 |
| 200 | 10 | 4,004 | 4,000 | 0.596747 | 10.0368 and -38.1024 |
| 200 | 1,000 | 4,004 | 4,000 | 0.697775 | 78.6427 and -2,551.57 |

There is no reference value, because the report only has the constant objective. The test checks the solution instead. If all four values at $`t = 0`$ are known, the equation can be followed step by step to the other wall. The test does this with the Runge-Kutta method, starting from the values that the model found, and gets the same potential and velocity everywhere, including the right values at $`t = 1`$. For $`R = 0`$, it compares with the exact solution.

For $`R = 1000`$, 40 intervals already give the velocity to about six digits. But following the equation from the start makes tiny errors in the start values much larger, so the two methods then differ by about 0.001. The test uses 200 intervals for this case.

## Source

- **Problem:** COPS 3.0 [1], with a Reynolds number of 10.

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 7.
