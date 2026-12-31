# Pump configuration

A liquid has to be moved, and its pressure has to rise by a given amount. There are three types of pumps. Pumps in series add up their pressure, and lines in parallel add up their flow. Choose the pumps, how they are connected and how fast they rotate, so that the cost is as low as possible.

These are the instances `ex1252` and `ex1252a` of MINLPLib [1], which are two ways to write the same problem. It is from a paper by Westerlund, Pettersson and Grossmann [2] and is also in the handbook by Floudas and others [3].

## Formulation

**Sets**

- $`i \in I`$: types of pumps

**Parameters**

- $`V`$: flow that has to be moved (`data.flow` in the code)
- $`\Delta`$: pressure that has to be added (`data.pressure`)
- $`c_i`$: fixed cost of a pump (`fixed_cost`)
- $`d_i`$: cost for the power of a pump (`power_cost`)
- $`\overline{P}_i`$: most power of a pump (`most_power`)
- $`a_i, b_i, e_i`$: power at full speed as a function of the flow (`power_a`, `power_b` and `power_c`)
- $`\alpha_i, \beta_i, \gamma_i`$: pressure at full speed as a function of the flow (`pressure_a`, `pressure_b` and `pressure_c`)

**Variables**

- $`u_i \in \{0, 1\}`$: 1 if the type is used (`use`)
- $`n_i \in \{0, \dots, 3\}`$: lines in parallel (`lines`)
- $`m_i \in \{0, \dots, 3\}`$: pumps in series in each line (`in_series`)
- $`s_i \in [0, 1]`$: speed as a part of the full speed (`speed`)
- $`v_i \ge 0`$: flow of a line (`flow`)
- $`p_i \ge 0`$: pressure that a pump adds (`pressure`)
- $`P_i \ge 0`$: power of a pump (`pump_power`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} (c_i + d_i P_i) n_i m_i \\
\text{s.t.} \quad & P_i = a_i s_i^3 + b_i s_i^2 v_i - e_i s_i v_i^2 && \forall i \in I \\
& p_i = \alpha_i s_i^2 + \beta_i s_i v_i - \gamma_i v_i^2 && \forall i \in I \\
& \sum_{i \in I} v_i n_i = V \\
& p_i m_i = \Delta u_i && \forall i \in I \\
& u_i \le n_i \le 3 u_i, \quad m_i \le 3 u_i && \forall i \in I \\
& s_i \le u_i, \quad v_i \le V u_i, \quad p_i \le \Delta u_i, \quad P_i \le \overline{P}_i u_i && \forall i \in I
\end{aligned}
```

The constraints say, in order:

1. The power of a pump depends on its speed and flow.
2. So does the pressure that it adds.
3. Together, the lines move the whole flow.
4. Each line adds the whole pressure.
5. A type that is used has one to three lines with up to three pumps.
6. A type that isn't used has no speed, flow, pressure or power.

The source also has the part of the flow that goes to each type as a variable, which isn't needed. It allows a type that is used but has no lines. This costs nothing, so the best cost is the same.

The model is nonconvex, and the solver looks for local optima. The code starts with one pump of each type at full speed. In a test, 40 random starts all gave the same cost.

## Run it

```bash
uv run python minlplib/pump_configuration/gamspy_model.py
```

It fits the demo license.

There is only one set of data, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

SBB, GAMSPy's default solver for this model, found a solution but can't prove that it is optimal.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `ex1252`, `ex1252a` | 21 | 31 | 128,893.74 | 128,893.74 [1] | Published |

MINLPLib lists lower bounds that are equal to this value, so the solution is a global optimum.

The best configuration has two lines with one pump of type 1, and one line with two pumps of type 2. The first ones move 160 each, and the other line moves 30.

## Source

- **Problem:** Westerlund, Pettersson and Grossmann [2] and the handbook [3]. We had no access to them, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`pump`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_pump.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition. The source gives no units.

References:

1. MINLPLib, instances [`ex1252`](https://www.minlplib.org/ex1252.html) and [`ex1252a`](https://www.minlplib.org/ex1252a.html).
2. T. Westerlund, F. Pettersson and I. E. Grossmann, "Optimization of Pump Configuration Problems as a MINLP Problem", *Computers and Chemical Engineering* 18, 9 (1994), pages 845-858.
3. C. A. Floudas and others, *Handbook of Test Problems in Local and Global Optimization*, Kluwer (1999).
