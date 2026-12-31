# Cyclic scheduling and control of a multiproduct reactor

One reactor makes five products, one after the other, and then starts again. The products only differ in the concentration in the reactor. Between two products, the flow through the reactor must change until the concentration fits the next product. What is made during this time has no value. Choose the order of the products, how long each one is made, and the flow during each change. The profit in an hour should be as large as possible.

This is the instance `case_1scv2` of MINLPLib [1].

## Formulation

**Sets**

- $`i, j \in I`$: products A to E
- $`(i, j) \in O`$: product $`j`$ is made right after product $`i`$ (`follows` in the code). This is the order.
- $`e \in \{1, \dots, 20\}`$: equal parts of a change
- $`p, r \in \{1, 2, 3\}`$: points in each part

**Parameters**

- $`d_i, \pi_i, s_i`$: demand in an hour, price, and cost to store a kg for an hour (`demand`, `price` and `storage_cost`)
- $`Q_i, C_i`$: flow and concentration while a product is made (`flow` and `concentration`)
- $`C_0 = 1`$: concentration of the feed
- $`R_i = Q_i (C_0 - C_i)`$: kg made in an hour (`rate`)
- $`V = 5000`$, $`k = 2`$: volume of the reactor and rate of the reaction
- $`\tau_p`$: place of a point in its part, from 0 to 1 (`point`)
- $`\Omega_{rp}`$: weights of the points for an integral up to point $`p`$ (`weight`)

**Variables**

- $`T \in [1, 6000]`$: length of the cycle in hours (`cycle`)
- $`t_i \ge 0`$: how long a product is made (`duration`)
- $`\theta_i \ge 5`$: length of the change after product $`i`$ (`change_time`)
- $`q_{iep} \in [0, 5000]`$, $`c_{iep} \ge 0`$: flow and concentration during the change after product $`i`$
- $`v_{iep}`$: change of the concentration in an hour (`slope`)

**Model** for a fixed order

```math
\begin{aligned}
\max \quad & \frac{1}{T} \left( \sum_{i \in I} \pi_i R_i t_i - 10\, D \right) - \sum_{i \in I} \frac{s_i}{2} R_i \left( 1 - \frac{t_i}{T} \right) t_i \\
\text{s.t.} \quad & \sum_{i \in I} (t_i + \theta_i) \le T \\
& R_i t_i \ge d_i T && \forall i \in I \\
& v_{iep} = \frac{q_{iep}}{V} (C_0 - c_{iep}) - k\, c_{iep}^3 && \forall i, e, p \\
& c_{iep} = c_{i,e-1,3} + \frac{\theta_i}{20} \sum_{r=1}^{3} \Omega_{rp} v_{ier} && \forall i, e, p \\
& q_{i,1,1} = Q_i, \quad q_{i,20,3} = Q_j, \quad c_{i,20,3} = C_j && \forall (i, j) \in O
\end{aligned}
```

For the first part of a change, $`c_{i,0,3}`$ is $`C_i`$.

**The changes.** The third constraint is the balance of the reactor: new material arrives with the flow, and the reaction uses some of it. The fourth one follows the concentration over time. This method is called Radau collocation. In each part, the speed of the change is a polynomial through three points.

**The cost of the changes.** $`D`$ measures how far the reactor is from the next product. Being far away late in the change costs more:

```math
D = \sum_{(i, j) \in O} \frac{1}{20} \sum_{e, p} \Omega_{p3}\, \frac{\theta_i}{20} (e - 1 + \tau_p) \left( (c_{iep} - C_j)^2 + (q_{iep} - Q_j)^2 \right)
```

**The order.** Only the order needs whole numbers. A cycle can start with any product, so there are just 24 orders. The code solves the model for each of them with CONOPT and keeps the best one. The model in the source has binary variables for the order. We tried this with SBB, but it often stopped at a worse order.

## Run it

```bash
uv run python minlplib/reactor_scheduling_control/gamspy_model.py
```

It fits the demo license. The numbers are in the file `data_loader.py`, so there is no `instances.csv`.

## Results

| Instance | Products | Variables | Constraints | Profit ($ in an hour) | Reference value | Type |
|---|---|---|---|---|---|---|
| `case_1scv2` | 5 | 911 | 621 | 7,888.57 | 7,888.57 [1] | Published |

The best order is A, E, D, C, B, with a cycle of 124.77 hours. The next best orders are A, D, E, C, B with 7,791.24 and A, E, C, D, B with 6,821.54.

CONOPT only finds local solutions, so our run doesn't prove that the value is the best. On MINLPLib, one solver (COUENNE) reports the same value as an upper bound. The bounds of all other solvers are much larger.

Four changes take 5 hours, which is the least that is allowed. The change from B to A takes 21 hours. A has the lowest concentration, and the reactor can't reach it faster. Even without any flow, only the reaction lowers the concentration, and it gets slower all the time.

## Source

- **Problem and data:** Flores-Tlacuahuac and Grossmann [2]. The numbers are from their file `caso-1-sc-v2.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.

References:

1. MINLPLib, instance [`case_1scv2`](https://www.minlplib.org/case_1scv2.html).
2. A. Flores-Tlacuahuac and I. E. Grossmann, "Simultaneous Cyclic Scheduling and Control of a Multiproduct CSTR", [minlp.org, problem 71](https://www.minlp.org/library/problem/index.php?i=71) (2009).
