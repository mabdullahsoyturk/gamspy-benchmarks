# Optimal transmission switching

This is the problem of the [AC optimal power flow](../ac_optimal_power_flow/README.md) with one more decision: each power line can be switched off. This can make the power cheaper, because the flows follow the laws of physics and can't be chosen freely.

This problem is also in MINLPLib, as the instances `transswitch` [1]. Fisher and others introduced it [2]. The data is from MATPOWER [3].

## Formulation

The sets, parameters and other variables are the same as for the [AC optimal power flow](../ac_optimal_power_flow/README.md).

**Variables**

- $`z_k \in \{0, 1\}`$: 1 if a line is on (`use` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{g \in G} c_g(p_g) \\
\text{s.t.} \quad & p_a = z_k \big( g_a v_i^2 + v_i v_j (g'_a \cos(\theta_i - \theta_j) + b'_a \sin(\theta_i - \theta_j)) \big) && \forall a = (k,i,j) \in A \\
& q_a = z_k \big( {-b_a} v_i^2 + v_i v_j (g'_a \sin(\theta_i - \theta_j) - b'_a \cos(\theta_i - \theta_j)) \big) && \forall a = (k,i,j) \in A \\
& \sum_{g \in G_i} p_g - P^d_i = g^s_i v_i^2 + \sum_{a = (k,i,j) \in A} p_a && \forall i \\
& \sum_{g \in G_i} q_g - Q^d_i = -b^s_i v_i^2 + \sum_{a = (k,i,j) \in A} q_a && \forall i \\
& p_a^2 + q_a^2 \le s_k^2 && \forall a = (k,i,j) \in A \text{ with a limit} \\
& \theta_{i_0} = 0
\end{aligned}
```

Only the first two constraints are different: a line that is off has no flow.

The local solver SBB misses good solutions if it solves this model directly. So the code searches step by step. It starts with all lines on. Then it switches every single line on or off, solves the model with these fixed lines, and keeps the best change. It stops when no change of a single line saves anything.

## Run it

```bash
uv run python minlplib/optimal_transmission_switching/gamspy_model.py                # example-congested
uv run python minlplib/optimal_transmission_switching/gamspy_model.py case14
uv run python minlplib/optimal_transmission_switching/gamspy_model.py case30 simple  # as in MINLPLib
```

These instances fit the demo license. [example-congested](../ac_optimal_power_flow/data/example-congested.m) is a small grid that we made up.

There is no `instances.csv`, because the code uses the [instances](../ac_optimal_power_flow/instances.csv) of the AC optimal power flow.

## Results

MINLPLib's instances leave out the transformers and the shunts. The option `simple` does the same.

| Instance | Variables | Constraints | Cost, all lines on | Best cost | Lines that are off | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `example-congested` | 51 | 52 | 5,960.21 | 5,949.55 | 2–5 | 5,949.55 | Proven |
| `case9` | 69 | 72 | 5,296.69 | 5,296.69 | none | | |
| `case14` | 138 | 108 | 8,081.52 | 8,081.42 | 3–4 | | |
| `case30` | 277 | 306 | 576.89 | 573.91 | 24–25 | | |
| `case39` | 328 | 354 | 41,864.18 | 41,857.16 | 17–27 | | |
| `case9`, `simple` | 69 | 72 | 5,296.69 | 5,296.69 | none | 5,296.69 [1] | Published |
| `case14`, `simple` | 138 | 108 | 8,082.58 | 8,082.58 | none | 8,082.58 [1] | Published |
| `case30`, `simple` | 277 | 306 | 576.89 | 573.92 | 24–25 | 573.92 [1] | Published |
| `case39`, `simple` | 328 | 354 | 41,869.05 | 41,866.12 | 17–27 | 41,866.12 [1] | Published |

The lines are given by their two buses. For `example-congested`, the tests also solve a convex relaxation, in which every set of lines can be off. No solution can cost less than its optimum, and this is at most 0.01% below our cost. The other solutions aren't proven to be optimal. On MINLPLib, the best lower bounds are far away, except for `transswitch0009r`.

## Source

- **Problem:** Fisher and others [2] with the equations of the AC optimal power flow.
- **Data:** our own grid, and the case files of MATPOWER [3]. See the [AC optimal power flow](../ac_optimal_power_flow/README.md) for their license.

References:

1. MINLPLib, instances [`transswitch0009r`](https://www.minlplib.org/transswitch0009r.html), [`transswitch0014r`](https://www.minlplib.org/transswitch0014r.html), [`transswitch0030r`](https://www.minlplib.org/transswitch0030r.html) and [`transswitch0039r`](https://www.minlplib.org/transswitch0039r.html).
2. E. B. Fisher, R. P. O'Neill and M. C. Ferris, "Optimal transmission switching", *IEEE Transactions on Power Systems* 23 (2008), 1346–1355.
3. R. D. Zimmerman, C. E. Murillo-Sánchez and R. J. Thomas, "MATPOWER: steady-state operations, planning, and analysis tools for power systems research and education", *IEEE Transactions on Power Systems* 26 (2011), 12–19.
