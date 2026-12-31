# Robot arm

The arm of a robot is a straight bar of length 5 that slides through a pivot, so that it can reach out more or less far. It can also turn from side to side and tilt up and down. Move it to another position as fast as possible, with motors of limited strength.

This is problem 8 of the COPS collection [1]. It goes back to the thesis of Monika Mössner-Beigel at Heidelberg University.

## Continuous problem

The position of the arm is given by how far its gripping end is from the pivot, $`\rho(t)`$, its horizontal angle $`\theta(t)`$, and its angle from the vertical direction, $`\phi(t)`$. Each of them has its own motor, with a force or torque between -1 and 1:

```math
L \rho'' = u_\rho, \quad I \sin(\phi)^2\, \theta'' = u_\theta, \quad I \phi'' = u_\phi, \quad \text{with } I = \frac{\rho^3 + (L - \rho)^3}{3}
```

$`I`$ is the moment of inertia. It is smallest when the pivot is in the middle of the bar, so pulling the arm in makes it easier to turn. The equations leave out some forces of a real robot arm (the Coriolis and centrifugal forces), as in the report.

The arm starts and ends at rest, with $`\rho = 4.5`$ and $`\phi = \pi / 4`$. Its horizontal angle goes from 0 to $`2 \pi / 3`$. The duration $`T`$ of the movement is to be minimized.

## Formulation

The duration is divided into $`n`$ intervals of equal length. The positions, speeds and forces at the time points between them are the variables, and the trapezoidal rule connects them: in each interval, the increase is the length of the interval times the average of the slopes at its two ends.

**Sets**

- $`i \in \{0, 1, \dots, n\}`$: time points
- $`a \in A`$: the three axes of movement, $`\rho`$, $`\theta`$ and $`\phi`$ (`reach`, `turn` and `tilt` in the code)

**Parameters**

- $`L = 5`$: length of the arm (`arm` in the code)
- $`b_a`$, $`e_a`$: position on axis $`a`$ at the start and the end (`start` and `end` in the code)

**Variables**

- $`T \ge 0`$: duration of the movement. Without this bound, the problem would have solutions that go back in time.
- $`p_{ia}`$: position on axis $`a`$ at time point $`i`$, with $`0 \le p_{i\rho} \le L`$, $`-\pi \le p_{i\theta} \le \pi`$ and $`0 \le p_{i\phi} \le \pi`$
- $`v_{ia}`$: speed on axis $`a`$
- $`u_{ia} \in [-1, 1]`$: force or torque for axis $`a`$

**Model**

With $`I_i = \frac13 \left( p_{i\rho}^3 + (L - p_{i\rho})^3 \right)`$ (`inertia` in the code), the accelerations are

```math
g_{i\rho} = \frac{u_{i\rho}}{L}, \quad g_{i\theta} = \frac{u_{i\theta}}{I_i \sin(p_{i\phi})^2}, \quad g_{i\phi} = \frac{u_{i\phi}}{I_i}
```

and the model is:

```math
\begin{aligned}
\min \quad & T \\
\text{s.t.} \quad & p_{i+1,a} = p_{ia} + \frac{T}{2n} \left( v_{ia} + v_{i+1,a} \right) && \forall i < n,\ a \in A \\
& v_{i+1,a} = v_{ia} + \frac{T}{2n} \left( g_{ia} + g_{i+1,a} \right) && \forall i < n,\ a \in A \\
& p_{0a} = b_a, \quad p_{na} = e_a, \quad v_{0a} = v_{na} = 0 && \forall a \in A
\end{aligned}
```

In the code, the second constraint is written separately for each axis (`push_reach`, `push_turn` and `push_tilt`).

The model is nonlinear, and the solver looks for a local optimum. As in the report, it starts from $`T = 1`$ and a movement that turns faster and faster, without any forces.

## Run it

```bash
uv run python cops/robot_arm/gamspy_model.py        # 100 intervals
uv run python cops/robot_arm/gamspy_model.py 200
```

The first one fits the demo license, and the second one needs a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Intervals | Variables | Constraints | Duration | Reference value | Type |
|---|---|---|---|---|---|
| 100 | 910 | 600 | 9.14269 | 9.14286 | Computed |
| 200 | 1,810 | 1,200 | 9.14140 | 9.14138 [1] | Published |
| 400 | 3,610 | 2,400 | 9.14103 | 9.14101 [1] | Published |

The report has no result for 100 intervals. With twice as many intervals, the error of the trapezoidal rule is about four times smaller, so its values for 200 and 400 intervals tell what to expect.

The test also applies the forces from the model without the trapezoidal rule. It follows the movement with the more accurate Runge-Kutta method, and the arm ends at rest in the right position.

In the solution, the arm is first pulled in and tilted closer to the vertical direction. Both make it easier to turn. In the second half, it reaches out and tilts back in the same way.

## Source

- **Problem and data:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 8 and Table 8.2.
