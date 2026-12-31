# Particle steering

A particle starts at rest and is pushed by a thrust that always has the same strength. Only its direction can be changed. Steer the particle so that it reaches a given height and flies horizontally at a given speed, as fast as possible.

This is problem 9 of the COPS collection [1], and a classic example from optimal control [2].

## Continuous problem

With $`y_1(t)`$ and $`y_2(t)`$ as the horizontal and vertical position, and $`u(t)`$ as the angle of the thrust, the particle moves like this:

```math
y_1'' = a \cos(u), \quad y_2'' = a \sin(u), \quad -\frac{\pi}{2} \le u \le \frac{\pi}{2}
```

The strength of the thrust is $`a = 100`$. At the end, the particle must be at the height $`h = 5`$ with the horizontal speed $`s = 45`$ and the vertical speed 0. How far it has flown doesn't matter. The duration $`T`$ is to be minimized. There is no gravity in this problem.

## Formulation

The duration is divided into $`n`$ intervals of equal length. The positions, speeds and angles at the time points between them are the variables, and the trapezoidal rule connects them: in each interval, the increase is the length of the interval times the average of the slopes at its two ends.

**Sets**

- $`i \in \{0, 1, \dots, n\}`$: time points
- $`d \in \{1, 2\}`$: horizontal and vertical direction (`across` and `up` in the code)

**Parameters**

- $`a = 100`$: strength of the thrust (`thrust` in the code)
- $`h = 5`$, $`s = 45`$: height and horizontal speed at the end (`height` and `speed` in the data)

**Variables**

- $`T \ge 0`$: duration of the flight
- $`y_{id}`$: position in direction $`d`$ at time point $`i`$ (`position` in the code)
- $`v_{id}`$: speed in direction $`d`$ at time point $`i`$ (`speed` in the code)
- $`u_i \in [-\pi / 2, \pi / 2]`$: angle of the thrust (`angle` in the code)

**Model**

```math
\begin{aligned}
\min \quad & T \\
\text{s.t.} \quad & y_{i+1,d} = y_{id} + \frac{T}{2n} \left( v_{id} + v_{i+1,d} \right) && \forall i < n,\ d \in \{1, 2\} \\
& v_{i+1,1} = v_{i1} + \frac{T}{2n}\, a \left( \cos(u_i) + \cos(u_{i+1}) \right) && \forall i < n \\
& v_{i+1,2} = v_{i2} + \frac{T}{2n}\, a \left( \sin(u_i) + \sin(u_{i+1}) \right) && \forall i < n \\
& y_{0d} = v_{0d} = 0 && \forall d \in \{1, 2\} \\
& y_{n2} = h, \quad v_{n1} = s, \quad v_{n2} = 0
\end{aligned}
```

The model is nonlinear, and the solver looks for a local optimum. As in the report, it starts from a steady climb and a steady increase of the horizontal speed.

## Run it

```bash
uv run python cops/particle_steering/gamspy_model.py        # 150 intervals
uv run python cops/particle_steering/gamspy_model.py 200
```

The first one fits the demo license, and the second one needs a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Intervals | Variables | Constraints | Duration | Reference value | Type |
|---|---|---|---|---|---|
| 150 | 756 | 600 | 0.554582 | 0.554571 | Computed |
| 200 | 1,006 | 800 | 0.554577 | 0.554577 [1] | Published |
| 400 | 2,006 | 1,600 | 0.554572 | 0.554572 [1] | Published |

This problem also has an exact solution [2]: the tangent of the angle falls at a constant rate. Here it goes from 1.4085 to -1.4085, so the thrust first points 54.6° up and in the end 54.6° down, and the flight takes 0.554571. The test computes this solution and compares it with the duration and the angles of the model. So the local optima are global ones, apart from the small error of the trapezoidal rule.

## Source

- **Problem and data:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 9 and Table 9.2.
2. A. E. Bryson and Y.-C. Ho, *Applied Optimal Control: Optimization, Estimation, and Control*, John Wiley & Sons (1975), pages 59–62.
