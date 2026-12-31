# Stationary gas network validation

A gas network has pipes and compressor stations. Gas enters at some nodes and leaves at others, and the amounts are known. In a pipe, gas flows from the higher to the lower pressure, and the pressure falls along the pipe. A compressor station can raise it again. Each station can be closed, let the gas pass, or run its compressor. Decide this for all stations, so that the network can carry the flows and all pressures and speeds stay within their limits.

There is no cost. The question is only if the flows are possible. The problem comes from the paper on the validation of nominations by M. E. Pfetsch and others [1], and the networks are from GasLib [2]. MINLPLib has the models as `gastrans040` and `gastrans135` [3].

## Formulation

**Sets**

- $`I`$: nodes
- $`A`$: pipes. Pipe $`a`$ goes from node $`i(a)`$ to node $`j(a)`$.
- $`C`$: compressor stations. Station $`c`$ goes from node $`i(c)`$ to node $`j(c)`$.

**Parameters**

- $`s_i`$: flow that enters (positive) or leaves (negative) at the node (`supply`)
- $`[\underline{p}_i, \overline{p}_i]`$: limits of the pressure
- $`\lambda_a`$: loss of squared pressure for a flow of 1 (`loss`). It depends on the length, diameter and roughness of the pipe.
- $`\beta_a`$: speed for a flow of 1 at a pressure of 1 bar (`speed`)
- $`\overline{q} = 10{,}000`$: largest flow in a pipe or station
- $`\underline{r}`$, $`\overline{r}`$: limits of the ratio of the pressures after and before a compressor (`min_ratio`, `max_ratio`)
- $`\underline{\phi}`$, $`\overline{\phi}`$: limits of the flow divided by the pressure before a compressor (`min_flow_rate`, `max_flow_rate`)
- $`\overline{u}`$: largest flow of a compressor (`max_flow`)
- $`\underline{w}`$, $`\overline{w}`$: limits of the power of a compressor (`min_power`, `max_power`)
- $`\underline{h}_c`$, $`\overline{h}_c`$: smallest pressure before and largest pressure after a running compressor (`low`, `high`)
- $`\gamma`$: factor for the power (`power_factor`)
- $`\sigma'`$, $`\sigma`$: coefficients of the surge line, which limits the flow of a running compressor from below (`surge_after`, `surge_before`). GasLib-40 has none, so both are 0 there.
- $`\eta = 0.2284`$: exponent for the power (`EXPONENT`)
- $`\Delta`$: largest difference of two pressures (`span`), and $`P`$: largest pressure of all nodes (`top`)

**Variables**

- $`p_i \in [\underline{p}_i, \overline{p}_i]`$: pressure in bar
- $`q_a \in [-\overline{q}, \overline{q}]`$: flow in the pipe in 1,000 m³ per hour (`flow`). It is negative if the gas flows from $`j(a)`$ to $`i(a)`$.
- $`y_c \in \{0, 1\}`$: 1 if the compressor runs (`on`)
- $`z_c \in \{0, 1\}`$: 1 if the gas passes the station without a compressor (`bypass`)
- $`u_c \ge 0`$: flow through the compressor (`raised`)
- $`v_c`$: flow that passes without the compressor (`passed`)
- $`w_c \ge 0`$: power of the compressor in kW (`power`)

**Model for the pipes and nodes**

$`\zeta(p) = 1 - 0.0029\, p + 8.55 \cdot 10^{-6} p^2`$ is the compressibility factor of the gas (`compressibility`).

```math
\begin{aligned}
& s_i + \sum_{a:\, j(a) = i} q_a + \sum_{c:\, j(c) = i} (u_c + v_c) = \sum_{a:\, i(a) = i} q_a + \sum_{c:\, i(c) = i} (u_c + v_c) && \forall i \\
& p_{i(a)}^2 - p_{j(a)}^2 = \lambda_a\, |q_a|\, q_a && \forall a \\
& -50\, p_i \le \beta_a\, q_a\, \zeta(p_i) \le 50\, p_i && \forall a,\; i \in \{i(a), j(a)\}
\end{aligned}
```

The constraints say, in order: no gas gets lost in a node, the pressure falls along a pipe, and the gas is never faster than 50 m/s.

**Model for the stations**

We write $`p = p_{i(c)}`$ for the pressure before the station, and $`p' = p_{j(c)}`$ for the pressure after it. All constraints are for each station $`c`$.

```math
\begin{aligned}
& y_c + z_c \le 1 \\
& -\overline{q}\, z_c \le v_c \le \overline{q}\, z_c \\
& -\Delta (1 - z_c) \le p' - p \le \Delta (1 - z_c) \\
& p \ge \underline{h}_c\, y_c, \qquad p' \le \overline{h}_c + (P - \overline{h}_c)(1 - y_c) \\
& p' \ge \underline{r}\, \big(p - P (1 - y_c)\big), \qquad p' \le \overline{r}\, p + P (1 - y_c) \\
& u_c \ge \underline{\phi}\, \big(p - P (1 - y_c)\big), \qquad u_c \le \overline{\phi}\, p, \qquad u_c \le \overline{u}\, y_c \\
& u_c \ge \sigma' \big(p' - P (1 - y_c)\big) - \sigma\, p \\
& w_c = \gamma\, u_c \left( \left( \frac{p'}{p} \right)^{\eta} - 1 \right) \\
& \underline{w}\, y_c \le w_c \le \overline{w}\, y_c
\end{aligned}
```

The first three lines are for the state of the station. If the gas passes without a compressor, both pressures are the same. The other lines are the limits of a running compressor: its two pressures, their ratio, its flow, the surge line and its power.

**Constants**

All of them are as in the GAMS models of GasLib [2]. For a pipe with length $`L`$, diameter $`D`$ and roughness $`k`$, the friction factor is $`f = (2 \log_{10}(D/k) + 1.138)^{-2}`$, and the area is $`\pi D^2 / 4`$. The mass flow for a flow of 1 is $`\rho / 3.6`$ kg/s, with the density $`\rho = 0.8284`$ kg/m³ of an ideal gas at 0 °C. Then

- $`\lambda_a`$ is $`f L / D`$ times the gas constant times the temperature, times $`\zeta`$ at the mean pressure of 41.01 bar, times the square of the mass flow per area, and times 273.15/272.31. The published equations of the pipes have this factor.
- $`\beta_a`$ is the mass flow per area times the gas constant times the temperature, also times 273.15/272.31.
- $`\gamma`$ is the mass flow times the gas constant times the temperature, times the compressibility factor of the network, divided by $`\eta`$ and by the efficiency 0.8.

The GasLib files give a norm density of 0.785 kg/m³. The GAMS models use 0.8284, the density of an ideal gas with the molar mass 18.5674 kg/kmol at 0 °C, and so do we.

## Run it

```bash
uv run python minlplib/gas_network_validation/gamspy_model.py              # GasLib-40
uv run python minlplib/gas_network_validation/gamspy_model.py GasLib-135
```

GasLib-40 fits the demo license, and GasLib-135 needs a full license.

## Results

SBB found a plan for both networks. This also proves the value 0 of MINLPLib, because the objective there is constant.

| Network | Nodes | Pipes | Stations | Variables | Constraints | Objective | Reference value | Type | Solver | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| GasLib-40 (`gastrans040`) | 40 | 39 | 6 | 109 | 331 | 0 | 0 [3] | Proven | SBB | Integer solution |
| GasLib-135 (`gastrans135`) | 135 | 141 | 29 | 421 | 1,304 | 0 | 0 [3] | Proven | SBB | Integer solution |

A test checks each plan with the data, without the equations of the model. We also put both plans into all constraints of the GAMS models of GasLib [2]. The largest error was less than 0.0001.

MINLPLib also has GasLib-582. That network has valves, control valves and resistors, which this model doesn't have.

## Source

- **Problem:** the paper on the validation of nominations [1], and the GAMS models on the website of GasLib [2]. We wrote our model from the meaning of their constraints. It is smaller: it has no extra nodes and valves in the stations, and no variables for the fuel. These don't change the plans that are possible. The GAMS models also have limits for the head of a compressor, which a running compressor always meets because of the limits of its ratio.
- **Data:** GasLib [2], version `v1-20211130`, license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The files in [data](data) are unchanged. The flows, pipes and pressures are the same as in the GAMS models from 2015.
- **Limits of the compressors:** GasLib describes a compressor by curves. The GAMS models have simple limits instead, and all stations of a network have the same ones. We took them from there into [compressors.csv](data/compressors.csv). For the surge line, we divided the published coefficients by the one of the flow. Both networks are in the repo, so there is no `instances.csv`.

References:

1. M. E. Pfetsch, A. Fügenschuh, B. Geißler and others, "Validation of nominations in gas network optimization: models, methods, and solutions", *Optimization Methods and Software* 30(1) (2015), pp. 15-53.
2. M. Schmidt, D. Aßmann, R. Burlacu and others, "GasLib – A library of gas network instances", *Data* 2(4) (2017), article 40. [Website](https://gaslib.zib.de/)
3. MINLPLib, instances [`gastrans040`](https://www.minlplib.org/gastrans040.html) and [`gastrans135`](https://www.minlplib.org/gastrans135.html).
