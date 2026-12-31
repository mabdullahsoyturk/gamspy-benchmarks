# Trigeneration with a heat exchanger network

A factory has hot streams that must become colder and cold streams that must become warmer. A new steam cycle burns fuel and makes power, which can be sold. The heat that is left from the steam cycle can warm streams of the factory. It can also run a chiller, which makes cold, or an organic cycle, which makes more power. Choose the heat exchangers, the fuels for each month and the size of a solar collector with the largest profit in a year.

This is the instance `heatexch_trigen` of MINLPLib [1].

## Formulation

**Sets**

- $`H`$: hot sides: the hot streams $`I`$, the condenser of the organic cycle, and the steam
- $`C`$: cold sides: the cold streams $`J`$, the chiller, the organic cycle, the cooling water, and the ice (cold from the chiller)
- $`S`$: steps, in this order: steam, stage 1, stage 2, water, ice. A hot stream passes the stages, then water, then ice. A cold stream passes the stages in the other direction, and then the steam.
- $`(s, h, c) \in M`$: possible heat exchangers
- $`T`$: months, and $`F`$: fuels

**Parameters**

- $`w_h, w_c`$: heat that a stream needs for each degree, in kW (`hot_flow`, `cold_flow`)
- $`u_h, u_c`$: how well the heat passes, in kW for each m² and degree (`hot_film`, `cold_film`)
- $`Q^{\max}_{hc}`$: largest heat of an exchanger (`most_heat`)
- $`\Gamma = 300`$: turns off a limit if there is no exchanger (`slack`)
- $`\tau_t`$: seconds in a month, $`G_t`$: heat of the sun for each m² in a month (`seconds`, `sun`)
- $`p_f`$: cost of a fuel in $/kJ, $`g_f`$: emissions in t/kJ, $`L_{ft}`$: most heat of a biofuel in a month (`fuel_cost`, `emissions`, `limit`)

**Variables** (all heat and power is in kW)

- $`y_{shc} \in \{0, 1\}`$: 1 if the exchanger is built (`build`)
- $`q_{shc} \ge 0`$: heat that it moves (`heat`)
- $`a_{shc}, b_{shc} \ge 10`$: difference of the temperatures at its warm end and at its cool end (`warm_gap`, `cool_gap`)
- $`\theta_{sh}`$: temperature of a hot stream before a step, $`\theta_{sc}`$: temperature of a cold stream after a step
- $`x_{ft} \ge 0`$: heat from a fuel in a month, $`z_t \ge 0`$: heat from the sun (`fuel`, `solar`)
- $`A \ge 0`$: area of the collector, $`v \in \{0, 1\}`$: 1 if it is built (`area`, `use_solar`)
- $`E`$: heat into the steam cycle, $`P^S, P^O`$: power of the steam cycle and the organic cycle
- $`r^C, r^O`$: heat from the steam cycle to the chiller and to the organic cycle
- $`k^S, k^O \ge 0`$: heat of both cycles that goes to the cooling water

**Model**

```math
\begin{aligned}
\max \quad & 8760\, (0.04\, P^S + 0.025\, P^O) + 5 \sum_{t} \tau_t \Big( g_{\text{coal}} z_t + \sum_{f} (g_{\text{coal}} - g_f)\, x_{ft} \Big) \\
& - \sum_{f,t} p_f \tau_t x_{ft} - \frac{0.012}{3600} \sum_t \tau_t z_t - 75526.61\, v - 40.78\, A \\
& - 10 \Big( \sum_{s,h} q_{s,h,\text{water}} + k^S + k^O \Big) - 322 \sum_{(s,h,c) \in M} \left( 13\, y_{shc} + D_{shc}^{0.83} \right) \\
\text{s.t.} \quad & w_h (\theta_{sh} - \theta_{s+1,h}) = \sum_{c} q_{shc} && \forall s, h \in I \\
& w_c (\theta_{sc} - \theta_{s+1,c}) = \sum_{h} q_{shc} && \forall s, c \in J \\
& q_{shc} \le Q^{\max}_{hc}\, y_{shc} && \forall (s,h,c) \in M \\
& a_{shc} \le \theta_{sh} - \theta_{sc} + \Gamma (1 - y_{shc}) && \forall (s,h,c) \in M \\
& b_{shc} \le \theta_{s+1,h} - \theta_{s+1,c} + \Gamma (1 - y_{shc}) && \forall (s,h,c) \in M \\
& E = \sum_f x_{ft} + z_t, \quad x_{ft} \le L_{ft} / \tau_t, \quad z_t \le G_t A / \tau_t && \forall f, t \\
& P^S = 0.35\, E, \quad P^O = 0.3\, R, \quad P^S + P^O \le 5000 \\
& E - P^S = q_{\text{steam}} + r^C + r^O + k^S \\
& q_{\text{ice}} = 0.7\, (q_{\text{chiller}} + r^C) \\
& R = q_{\text{organic}} + r^O, \quad R - P^O = q_{\text{condenser}} + k^O \\
& A \le 10^6\, v
\end{aligned}
```

- $`q_{\text{steam}}`$, $`q_{\text{ice}}`$ and so on are the heat of all exchangers with this unit.
- $`D_{shc}`$ is the area of an exchanger in m²: $`q\, (1/u_h + 1/u_c) / \left( a b (a + b) / 2 \right)^{1/3}`$. The last part is a formula for the mean difference of the temperatures. The source rounds the exponent to 0.33333, and so do we. A power with an exponent below 1 has no slope at 0, so the code adds $`10^{-6}`$ to $`D`$.
- After the last step, a hot stream has its final temperature. Before the last step, a cold stream has its first temperature. The other sides (steam, water, ...) have fixed temperatures at both ends. They are in the file `data_loader.py`.
- The steam cycle gets the same heat in all months.
- The tax credit is 5 $ for each ton of CO₂ less than with coal.

**Start values.** SBB only finds local solutions for this model. The code solves it from 6 random start values and keeps the best solution.

## Run it

```bash
uv run python minlplib/trigeneration/gamspy_model.py
```

It fits the demo license. The numbers are in the folder [data](data) and in the file `data_loader.py`, so there is no `instances.csv`.

## Results

| Instance | Hot streams | Cold streams | Stages | Variables | Constraints | Profit ($ in a year) | Published value |
|---|---|---|---|---|---|---|---|
| `heatexch_trigen` | 3 | 2 | 2 | 298 | 236 | 1,005,532.29 | 1,001,973.08 [1] [2] |

**Our design is better than the published one.** MINLPLib says that 1,001,973.08 is proven to be the best value. This is only true for the numbers in the source, which forbid some designs by mistake. The source also has a number like $`\Gamma`$ for each pair, but it takes the largest difference between the temperatures of both sides. This is too small if the cold side is the warmer one.

For example, the condenser has 31 °C, and the cold stream C2 goes from 35 to 55 °C. The source uses $`\Gamma = 25`$ for this pair. Without an exchanger, its constraint is $`10 \le 31 - \theta + 25`$. So C2 can never be warmer than 46 °C in the stages, although there is no condenser.

If we use the numbers of the source, we get the published value. A test checks this. Another test follows all streams through our design and computes the profit again.

Our design has 5 heat exchangers, and the published one has 6. The hot stream H1 warms C2 with 725 kW, and steam only warms C1. The ice cools all three hot streams. The steam cycle makes 4,992 kW, with coal and some biomass. The organic cycle makes the other 8 kW from heat that is left. The solar collector isn't used. The condenser can't warm anything, because it is colder than both cold streams. We can't prove that this design is the best one.

The source doesn't link the area of the solar collector to its binary variable, so its model can build a collector without the fixed cost. Our model has this link. It doesn't change the results.

The text of the source and its file have some different numbers, for example the temperatures of the organic cycle and the sun in December. We use the numbers of the file, like MINLPLib.

## Source

- **Problem and data:** Lira-Barragán, Ponce-Ortega, Serna-González and El-Halwagi [2]. The numbers are from their file `Trigeneration-Max_Profit-Point_B.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.

References:

1. MINLPLib, instance [`heatexch_trigen`](https://www.minlplib.org/heatexch_trigen.html).
2. L. F. Lira-Barragán, J. M. Ponce-Ortega, M. Serna-González and M. M. El-Halwagi, "Sustainable Integration of Trigeneration Systems with Heat Exchanger Networks", [minlp.org, problem 176](https://www.minlp.org/library/problem/index.php?i=176) (2014).
