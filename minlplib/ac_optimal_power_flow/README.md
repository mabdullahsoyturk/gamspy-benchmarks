# AC optimal power flow

A power grid has generators, buses with a demand, and lines between the buses. Decide the power of each generator and the voltage at each bus so that the demand is met at the least cost.

This problem is also in MINLPLib, as the instances `powerflow` [1]. The data is from MATPOWER [2].

## Formulation

The voltages, currents and powers are complex numbers. The model uses the size and the angle of each voltage (polar coordinates). A power has an active part $`p`$ and a reactive part $`q`$.

**Sets**

- $`I`$: buses. The reference bus $`i_0`$ has the angle 0.
- $`G`$: generators, and $`G_i`$ are the ones at bus $`i`$ (`at` in the code)
- $`A`$: arcs $`(k, i, j)`$, which are line $`k`$ seen from bus $`i`$, with bus $`j`$ at the other end (`arc`). Each line has two arcs.

**Parameters**

- $`P^d_i, Q^d_i`$: demand (`demand_p`, `demand_q`)
- $`g^s_i, b^s_i`$: conductance and susceptance of a shunt, which connects the bus to the ground (`shunt_g`, `shunt_b`)
- $`g_a, b_a`$: conductance and susceptance of an arc for the voltage at bus $`i`$ (`own_g`, `own_b`)
- $`g'_a, b'_a`$: the same for the voltage at the other end (`other_g`, `other_b`)
- $`s_k`$: largest power of a line, if it has a limit (`limit`)
- $`c_g(p)`$: cost of a generator, a quadratic function (`square`, `linear`, `fixed`)

**Variables**

- $`v_i`$: size of the voltage, with limits (`voltage`)
- $`\theta_i`$: angle of the voltage (`angle`)
- $`p_g, q_g`$: power of a generator, with limits (`make_p`, `make_q`)
- $`p_a, q_a`$: power that goes from bus $`i`$ into an arc (`flow_p`, `flow_q`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{g \in G} c_g(p_g) \\
\text{s.t.} \quad & p_a = g_a v_i^2 + v_i v_j (g'_a \cos(\theta_i - \theta_j) + b'_a \sin(\theta_i - \theta_j)) && \forall a = (k,i,j) \in A \\
& q_a = -b_a v_i^2 + v_i v_j (g'_a \sin(\theta_i - \theta_j) - b'_a \cos(\theta_i - \theta_j)) && \forall a = (k,i,j) \in A \\
& \sum_{g \in G_i} p_g - P^d_i = g^s_i v_i^2 + \sum_{a = (k,i,j) \in A} p_a && \forall i \\
& \sum_{g \in G_i} q_g - Q^d_i = -b^s_i v_i^2 + \sum_{a = (k,i,j) \in A} q_a && \forall i \\
& p_a^2 + q_a^2 \le s_k^2 && \forall a = (k,i,j) \in A \text{ with a limit} \\
& \theta_{i_0} = 0
\end{aligned}
```

The constraints say, in order:

1. The voltages at both ends of a line give the active power
2. and the reactive power that go into it.
3. The active power is balanced at each bus.
4. The reactive power is balanced, too.
5. The power at both ends of a line is within its limit.
6. Only the differences of the angles matter, so one of them is 0.

The loader computes the parameters of the arcs from the resistance, reactance and charging of each line, and from the ratio and shift of its transformer.

## Run it

```bash
uv run python minlplib/ac_optimal_power_flow/gamspy_model.py                # example
uv run python minlplib/ac_optimal_power_flow/gamspy_model.py case9
uv run python minlplib/ac_optimal_power_flow/gamspy_model.py case14 simple  # as in MINLPLib
```

We made up [example](data/example.m) and [example-congested](data/example-congested.m), two small grids with 5 buses. The second one is for the [transmission switching](../optimal_transmission_switching/README.md). The code downloads the cases of MATPOWER when they are first used. All instances up to `case57` fit the demo license, but `case118` needs a full one.

## Results

MINLPLib's instances leave out the transformers and the shunts. They also merge parallel lines, which only `case57` and `case118` have. The option `simple` leaves out the transformers and the shunts, but keeps the parallel lines. For `case9` to `case39`, our values are then the same as there. Without it, the model has the full data of the case. The tests check these solutions with complex numbers and the numbers of the case file.

| Instance | Variables | Constraints | Cost | Cost with `simple` | Reference value for `simple` | Type |
|---|---|---|---|---|---|---|
| `example` | 36 | 40 | 5,878.85 | 5,882.14 | 5,882.14 | Proven |
| `case9` | 60 | 72 | 5,296.69 | 5,296.69 | 5,296.69 [1] | Published |
| `case14` | 118 | 108 | 8,081.52 | 8,082.58 | 8,082.58 [1] | Published |
| `case30` | 236 | 306 | 576.89 | 576.89 | 576.89 [1] | Published |
| `case39` | 282 | 354 | 41,864.18 | 41,869.05 | 41,869.05 [1] | Published |
| `case57` | 448 | 434 | 41,737.79 | not found | | |
| `case118` | 1,088 | 980 | 129,660.69 | 129,659.71 | 129,657.09 [1] | Published |

CONOPT finds local optima. For `example`, the tests also solve a convex relaxation. No solution can cost less than its optimum, and this is at most 0.01% below our cost, with and without `simple`. For `case57`, MINLPLib has no solution, and CONOPT finds none either without the transformers and shunts. For `case118`, our value is 0.002% higher than the published one, because MINLPLib merges the parallel lines in a way that isn't exact. With its merged lines, our model gives 129,657.10.

MINLPLib has two versions of each instance. The names with `r` use rectangular coordinates, and the ones with `p` polar coordinates.

## Source

- **Problem and data:** the case files of [MATPOWER](https://github.com/MATPOWER/matpower/tree/30ac98f357da464a7de6754cb1ae9ee530e0d4d6/data) [2]. MATPOWER has a 3-clause BSD license, but this license doesn't cover the case files. Its authors write that most of this data was included with permission or comes from a public source. `case9` is from a book by Chow, and `case14` is a test case of the IEEE.

References:

1. MINLPLib, instances [`powerflow0009r`](https://www.minlplib.org/powerflow0009r.html), [`powerflow0014r`](https://www.minlplib.org/powerflow0014r.html) and others.
2. R. D. Zimmerman, C. E. Murillo-Sánchez and R. J. Thomas, "MATPOWER: steady-state operations, planning, and analysis tools for power systems research and education", *IEEE Transactions on Power Systems* 26 (2011), 12–19.
