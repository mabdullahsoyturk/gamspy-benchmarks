# Hang glider

A hang glider starts at a height of 1,000 meters and has to be at 900 meters at the end, with the same speed as at the start. On its way, it crosses an area where warm air rises. Control the lift of the wing so that the glider flies as far as possible.

This is problem 11 of the COPS collection [1], which is based on Bulirsch et al. [2]. The report gives no units, but its numbers fit meters, seconds and kilograms.

## Continuous problem

The glider is at the distance $`x(t)`$ and the height $`y(t)`$. The control is the lift coefficient $`c(t)`$, between 0 and $`c_{\max}`$. The warm air rises with the speed $`u(x)`$, which is highest at $`x = 2.5\,r_c`$, so the glider rises with the speed $`w`$ compared to the air around it, and its total speed in the air is $`v`$:

```math
u(x) = u_c (1 - r)\, e^{-r} \ \text{with } r = \left( \frac{x}{r_c} - 2.5 \right)^2, \quad w = y' - u(x), \quad v = \sqrt{(x')^2 + w^2}
```

The drag acts against the direction of the flight, and the lift at a right angle to it. Both grow with $`v^2`$:

```math
\begin{aligned}
x'' &= -\frac{\rho S}{2m}\, v \left( d\, x' + c\, w \right) \\
y'' &= \frac{\rho S}{2m}\, v \left( c\, x' - d\, w \right) - g \qquad \text{with the drag coefficient } d = c_0 + c_1 c^2
\end{aligned}
```

The report writes these equations with the angle $`\eta`$ of the flight. They become shorter with $`\sin \eta = w / v`$ and $`\cos \eta = x' / v`$. The duration $`T`$ is free, and the distance $`x(T)`$ is to be maximized.

## Formulation

The duration is divided into $`n`$ intervals of equal length. The positions, speeds and lift coefficients at the time points between them are the variables, and the trapezoidal rule connects them: in each interval, the increase is the length of the interval times the average of the slopes at its two ends.

**Set**

- $`i \in \{0, 1, \dots, n\}`$: time points

**Parameters**

- $`y^0 = 1000`$, $`y^T = 900`$: height at the start and the end (`start_height` and `end_height` in the code)
- $`p^0 = 13.23`$, $`q^0 = -1.288`$: forward and upward speed at the start and the end (`forward` and `upward` in the data)
- $`u_c = 2.5`$, $`r_c = 100`$: strength and radius of the rising air (`updraft` and `radius` in the code)
- $`m = 100`$, $`g = 9.81`$: mass and gravity
- $`S = 14`$, $`\rho = 1.13`$: area of the wing and density of the air (`wing` and `air` in the code)
- $`c_{\max} = 1.4`$: largest lift coefficient (`max_lift` in the code)
- $`c_0 = 0.034`$, $`c_1 = 0.069662`$: drag without lift, and additional drag from lift (`drag` and `lift_drag` in the data)

**Variables**

- $`T \ge 0`$: duration of the flight
- $`x_i \ge 0`$, $`y_i`$: distance and height at time point $`i`$
- $`p_i \ge 0`$, $`q_i`$: forward and upward speed (`forward` and `upward` in the code)
- $`c_i \in [0, c_{\max}]`$: lift coefficient (`lift` in the code)

**Model**

With $`f_i = \frac{\rho S}{2m} \sqrt{p_i^2 + w_i^2}`$ (`push` in the code), $`w_i = q_i - u(x_i)`$ (`rise`) and $`d_i = c_0 + c_1 c_i^2`$ (`drag`), the accelerations are

```math
a_i = -f_i \left( d_i p_i + c_i w_i \right), \quad b_i = f_i \left( c_i p_i - d_i w_i \right) - g
```

and the model is:

```math
\begin{aligned}
\max \quad & x_n \\
\text{s.t.} \quad & x_{i+1} = x_i + \frac{T}{2n} \left( p_i + p_{i+1} \right) && \forall i < n \\
& y_{i+1} = y_i + \frac{T}{2n} \left( q_i + q_{i+1} \right) && \forall i < n \\
& p_{i+1} = p_i + \frac{T}{2n} \left( a_i + a_{i+1} \right) && \forall i < n \\
& q_{i+1} = q_i + \frac{T}{2n} \left( b_i + b_{i+1} \right) && \forall i < n \\
& x_0 = 0, \quad y_0 = y^0, \quad y_n = y^T \\
& p_0 = p_n = p^0, \quad q_0 = q_n = q^0
\end{aligned}
```

The model is nonlinear, and the solver looks for a local optimum. It starts from a flight that keeps its speed from the start to the end, which takes 77.6 seconds. The report starts from a flight that takes 1 second and covers only 13 meters. With that start, the solver finds a slightly worse local optimum for 100 intervals (1,254.61, which one solver in the report also found).

## Run it

```bash
uv run python cops/hang_glider/gamspy_model.py        # 100 intervals
uv run python cops/hang_glider/gamspy_model.py 200
```

The first one fits the demo license, and the second one needs a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Intervals | Variables | Constraints | Distance | Reference value | Type |
|---|---|---|---|---|---|
| 100 | 506 | 400 | 1,255.06 | 1,255.05 [1] | Published |
| 200 | 1,006 | 800 | 1,248.90 | 1,248.89 [1] | Published |
| 400 | 2,006 | 1,600 | 1,247.97 | 1,247.97 [1] | Published |

The solvers in the report don't agree on this problem. The reference values are the best ones that they found.

The test follows the flight with the lift coefficients from the model and a more accurate method (Runge-Kutta). It ends at almost the same distance and height.

## Source

- **Problem and data:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 11 and Table 11.2.
2. R. Bulirsch, E. Nerz, H. J. Pesch and O. von Stryk, "Combining direct and indirect methods in nonlinear optimal control: Range maximization of a hang glider", in *Optimal Control*, Birkhäuser (1993), 273–288.
