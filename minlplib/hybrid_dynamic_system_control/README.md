# Hybrid dynamic system control

A state changes over time. Its speed is 3 while it is below zero, and 1 while it is above. Such a system is called hybrid, because it has a smooth part and a sudden switch. Follow the state on a grid of ten steps, and make the switch at the right moment.

These are the instances `hybriddynamic_fixed` and `hybriddynamic_var` of MINLPLib [1]. In the first one, all steps have the same length. In the second one, each step can be up to 20% longer or shorter.

## Formulation

The state $`x(t)`$ starts at -2 and is followed for 2 units of time:

```math
\min \left( x(2) - \frac{5}{3} \right)^2 + \int_0^2 x(t)^2 dt \quad \text{s.t.} \quad \frac{dx}{dt} = 2 - \operatorname{sgn}(x),\quad x(0) = -2
```

**Set**

- $`t \in \{0, \dots, 10\}`$: points in time. Step $`t`$ ends at the point $`t`$.

**Variables**

- $`-2 \le x_t \le 2`$: state (`x` in the code)
- $`h_t`$: length of the step, which is 0.2 or between 0.16 and 0.24 (`length`)
- $`b_t \in \{0, 1\}`$: 1 if the state is above zero during the step, and 0 if it is below (`above`)

**Model**

```math
\begin{aligned}
\min \quad & \left( x_{10} - \frac{5}{3} \right)^2 + \sum_{t \ge 1} h_t x_t^2 \\
\text{s.t.} \quad & x_t = x_{t-1} + h_t (3 - 2 b_t) && \forall t \ge 1 \\
& -2 (1 - b_t) \le x_t \le 2 b_t && \forall t \ge 1 \\
& -2 (1 - b_t) \le x_{t-1} \le 2 b_t && \forall t \ge 1 \quad \text{(only if the lengths can change)} \\
& \sum_{t \ge 1} h_t = 2 && \text{(only if the lengths can change)} \\
& x_0 = -2
\end{aligned}
```

The constraints say, in order:

1. The state moves with the speed 3 or 1.
2. The binary variable must fit to the state at the end of the step.
3. It must also fit to the state at the start of the step. So the state crosses zero exactly between two steps.
4. All steps together take 2 units of time.
5. The state starts at -2.

## Run it

```bash
uv run python minlplib/hybrid_dynamic_system_control/gamspy_model.py        # hybriddynamic_fixed
uv run python minlplib/hybrid_dynamic_system_control/gamspy_model.py 0.2    # hybriddynamic_var
```

Both fit the demo license. All numbers are in the model, so there is no `instances.csv` and no data loader.

## Results

SBB, GAMSPy's default solver for this model, found these solutions. MINLPLib lists lower bounds that are equal to the values, so they are the global optima.

| Instance | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| `hybriddynamic_fixed` | 31 | 30 | 1.47378 | 1.47378 [1] | Published |
| `hybriddynamic_var` | 31 | 51 | 1.53642 | 1.53642 [1] | Published |

Without a grid, the problem can be solved by hand. The state reaches zero at the time 2/3 and ends at 4/3, and the objective is $`1 + 64 / 81 \approx 1.790`$. With steps of the same length, the speed already changes at 0.6, and the state ends at 1.2. There is no other solution with these steps. With variable lengths, the switch is exactly at 2/3, and the state ends at 4/3. The rest of the difference comes from the integral, which is only a sum of ten parts here.

## Source

- **Problem and data:** Baumrucker and Biegler [2]. The numbers are from their files `del_asl_miqp.gms` and `del_asl_minlp.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.

References:

1. MINLPLib, instances [`hybriddynamic_fixed`](https://www.minlplib.org/hybriddynamic_fixed.html) and [`hybriddynamic_var`](https://www.minlplib.org/hybriddynamic_var.html).
2. B. T. Baumrucker and L. T. Biegler, "MINLP and MPCC Strategies for Optimization of a Class of Hybrid Dynamic Systems", [minlp.org, problem 27](https://www.minlp.org/library/problem/index.php?i=27) (2009).
