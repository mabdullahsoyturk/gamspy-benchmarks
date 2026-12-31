# Goddard rocket

A rocket flies straight up. Its thrust can be controlled, but burning the fuel quickly makes it fast while the air is still dense, and burning it slowly means carrying the fuel for longer. Choose the thrust over time so that the rocket gets as high as possible.

This is problem 10 of the COPS collection [1], and a classic problem of optimal control, named after the rocket pioneer Robert Goddard. The data come from Bryson [2].

## Continuous problem

The state of the rocket at time $`t`$ is given by its altitude $`h`$ (from the center of the earth), its speed $`v`$ and its mass $`m`$. The control is the thrust $`u`$, between 0 and $`u_{\max}`$:

```math
h' = v, \quad v' = \frac{u - D(h, v)}{m} - g(h), \quad m' = -\frac{u}{c}
```

The air resistance $`D`$ grows with the square of the speed and falls quickly with the altitude. Gravity $`g`$ falls slowly:

```math
D(h, v) = D_c v^2 \exp\left( -h_c\, \frac{h - h_0}{h_0} \right), \quad g(h) = g_0 \left( \frac{h_0}{h} \right)^2
```

The rocket starts at rest, and all of its fuel is used up at the end. The duration $`T`$ of the flight is free. The goal is to maximize the altitude at the end.

## Formulation

The duration is divided into $`n`$ intervals of equal length. The state and the thrust at the time points between them are the variables, and the trapezoidal rule connects them: in each interval, the increase is the length of the interval times the average of the slopes at its two ends.

**Set**

- $`i \in \{0, 1, \dots, n\}`$: time points

**Parameters**

The units are chosen so that three of the numbers are 1.

- $`h_0 = 1`$, $`m_0 = 1`$: altitude and mass at the start (`ground` and `full` in the code)
- $`m_f = 0.6`$: mass without fuel (`empty` in the code)
- $`g_0 = 1`$: gravity on the ground (`gravity` in the code)
- $`u_{\max} = 3.5`$: full thrust (`max_thrust` in the code)
- $`D_c = 310`$: air resistance on the ground at a speed of 1 (`drag` in the code)
- $`h_c = 500`$: how fast the air gets thinner with the altitude (`thinning` in the code)
- $`c = 0.5`$: thrust from burning one unit of fuel per unit of time (`exhaust` in the code)

**Variables**

- $`T \ge 0`$: duration of the flight
- $`h_i \ge h_0`$: altitude at time point $`i`$
- $`v_i \ge 0`$: speed at time point $`i`$
- $`m_i \in [m_f, m_0]`$: mass at time point $`i`$
- $`u_i \in [0, u_{\max}]`$: thrust at time point $`i`$

**Model**

With the acceleration $`a_i = (u_i - D(h_i, v_i)) / m_i - g(h_i)`$:

```math
\begin{aligned}
\max \quad & h_n \\
\text{s.t.} \quad & h_{i+1} = h_i + \frac{T}{2n} \left( v_i + v_{i+1} \right) && \forall i < n \\
& v_{i+1} = v_i + \frac{T}{2n} \left( a_i + a_{i+1} \right) && \forall i < n \\
& m_{i+1} = m_i - \frac{T}{2n} \cdot \frac{u_i + u_{i+1}}{c} && \forall i < n \\
& h_0 = 1, \quad v_0 = 0, \quad m_0 = 1, \quad m_n = m_f
\end{aligned}
```

The model is nonlinear, and the solver looks for a local optimum. As in the report, it starts from half of the full thrust and a steady loss of mass.

## Run it

```bash
uv run python cops/goddard_rocket/gamspy_model.py        # 200 intervals
uv run python cops/goddard_rocket/gamspy_model.py 400
```

The first one fits the demo license, and the second one needs a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Intervals | Variables | Constraints | Highest altitude | Reference value | Type |
|---|---|---|---|---|---|
| 200 | 805 | 600 | 1.012836 | 1.012837 | Computed |
| 400 | 1,605 | 1,200 | 1.012836 | 1.01283 [1] | Published |

The first reference value uses what is known about the best flight. The rocket first flies with full thrust. When it is fast enough, it reduces the thrust to keep a balance between the losses from air resistance and from gravity: $`D(h, v) \cdot (1 + v / c) = m \cdot g(h)`$. When the fuel is used up, it flies on without thrust until it stops. The test follows these three phases with an accurate method (Runge-Kutta) and gets an altitude of 1.012837. So the local optima are as good as this flight, apart from the small error of the trapezoidal rule. The value in the report seems to be cut off after five decimals instead of rounded.

In the second phase, the thrust in the model's solution jumps up and down between neighboring time points. This hardly changes the altitude.

## Source

- **Problem and data:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 10 and Table 10.2.
2. A. E. Bryson, *Dynamic Optimization*, Addison-Wesley (1999), pages 392–394.
