# Distillation sequence design

A mixture of five components must be separated into its pure components. Each distillation column splits a mixture into a light part, which leaves at the top, and a heavy part, which leaves at the bottom. For example, the column A/BCDE takes the mixture ABCDE and separates A from the rest. Choose the columns with the smallest cost in a year.

This is the instance `sepasequ_convent` of MINLPLib [1].

## Formulation

**Sets**

- $`i \in I`$: components A to E, from the most to the least volatile
- $`s \in S`$: mixtures of at least two neighboring components, such as BCD
- $`c \in C`$: the 20 possible columns. $`C_s`$ are the columns that take the mixture $`s`$, and $`P_s`$ are the columns where $`s`$ leaves at the top or at the bottom (`separates` and `creates` in the code).
- $`T_c, B_c`$: components that leave column $`c`$ at the top and at the bottom

**Parameters**

- $`\alpha_i`$: volatility
- $`F_i`$: flow of the component in the feed, in 100 kmol in an hour
- $`r = 1.2`$: vapor in a column divided by the smallest possible vapor (`reflux`)
- $`h_i, w_i`$: heat to evaporate the component in kJ/mol, and its weight in g/mol
- $`K_c`$: cost of a column in 10,000 $ in a year

**Variables**

- $`\theta_c`$: root of the equation of Underwood (`root`)
- $`V_c`$: vapor in the column (`vapor`)
- $`u_c \in \{0, 1\}`$: 1 if the column is built (`use`)

A column separates its two parts completely. So its flows and its cost only depend on the column itself, and not on the other columns. The code uses this and works in three steps.

**1. Find the vapor.** For each possible column, solve the equations of Underwood:

```math
\sum_{i \in T_c \cup B_c} \frac{\alpha_i F_i}{\alpha_i - \theta_c} = 0, \qquad V_c = r \sum_{i \in T_c} \frac{\alpha_i F_i}{\alpha_i - \theta_c}
```

The root $`\theta_c`$ must be between the volatilities of the two components at the cut.

**2. Compute the costs.** The cost of a column in $ in a year is

```math
\begin{aligned}
10^4 K_c = {} & 2 \cdot 100 \cdot 8 V_c \left( 5.09\, \bar{h}(B_c) + 0.19\, \bar{h}(T_c) \right) && \text{steam and cooling water} \\
& + 4.22 \left( 603.8\, A_c (0.6 N_c + 4) + 5307 \right) && \text{shell} \\
& + 1.2 N_c \left( 571.1 + 406.8 A_c + 22.83 A_c^2 \right) && \text{trays} \\
& + 2 \cdot 15000 && \text{two heat exchangers}
\end{aligned}
```

- $`\bar{h}(B_c)`$ and $`\bar{h}(T_c)`$ are the mean heat of the parts that leave at the bottom and at the top. The components have the same shares as in the feed.
- The plant runs 8,000 hours in a year. So 1 kJ/mol and 100 kmol/h are 100 · 8 GJ in a year. The factor 2 at the start is a mistake in the source (see the results).
- $`N_c`$ is the number of trays. It is twice the smallest possible number, which the equation of Fenske gives for a column that sends 98% of each component to the right side. $`\alpha_l`$ and $`\alpha_h`$ are the volatilities of the two components at the cut:

```math
N_c = 2\, \frac{\ln \left( (0.98 / 0.02)^2 \right)}{\ln (\alpha_l / \alpha_h)}
```

- $`A_c`$ is the area of the column in m². It is the flow of the vapor in kg/h divided by the largest flow through 1 m². The source uses the mean weight $`\bar{w}`$ and the vapor density $`\rho`$ of the feed for all columns, and 810 is the density of the liquid in kg/m³:

```math
A_c = \frac{100\, V_c\, \bar{w}}{0.6 \cdot 329 \cdot 0.8 \sqrt{810 \rho}}, \qquad \rho = \frac{0.5\, \bar{w}}{0.082 \cdot 358.122}
```

The 98% are only used for the number of trays. All flows assume a complete split.

**3. Choose the columns.**

```math
\begin{aligned}
\min \quad & \sum_{c \in C} K_c u_c \\
\text{s.t.} \quad & \sum_{c \in C_s} u_c = \sum_{c \in P_s} u_c + [s = \text{ABCDE}] && \forall s \in S \\
& u_c \in \{0, 1\} && \forall c \in C
\end{aligned}
```

The constraint says that each mixture that exists needs one column. The model in the source does all three steps at the same time, so it is nonlinear and has 641 variables. Our last step is a very small linear model.

## Run it

```bash
uv run python minlplib/distillation_sequence_design/gamspy_model.py
```

It fits the demo license. The numbers are in the file `data_loader.py`, so there is no `instances.csv`.

## Results

| Instance | Components | Variables | Constraints | Cost (10,000 $ in a year) | Reference value | Type |
|---|---|---|---|---|---|---|
| `sepasequ_convent` | 5 | 20 | 10 | 482.4998 | 482.4998 [1] | Published |

The size is the one of the model that chooses the columns. It is linear, so CPLEX proves that the solution is optimal.

| Column | Cost |
|---|---|
| A/BCDE | 65.15 |
| B/CDE | 58.77 |
| CD/E | 229.25 |
| C/D | 129.33 |

There are two differences to the results in the source:

- **Another sequence:** the source reports the columns A/BCDE, B/CDE, C/DE and D/E. With our numbers, they cost 489.08, so they aren't the best choice.
- **Too much heat:** the source multiplies the heat by the feed, but the vapor already contains the feed. So the energy costs are twice too high. We keep this to compare the values (`heat_factor` in the code). Without it, the same four columns are the best, and the cost is 337.64.

MINLPLib has a second instance, `sepasequ_complex`, where columns can share heat. It isn't included.

## Source

- **Problem and data:** Caballero and Grossmann [2]. The numbers are from their file `Conventional.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.
- **More about the problem:** Caballero and Grossmann [3]. We had no access to this paper.

References:

1. MINLPLib, instance [`sepasequ_convent`](https://www.minlplib.org/sepasequ_convent.html).
2. J. A. Caballero and I. E. Grossmann, "Optimal Separation Sequences Based on Distillation: From Conventional to Fully Thermally Coupled Systems", [minlp.org, problem 69](https://www.minlp.org/library/problem/index.php?i=69) (2009).
3. J. A. Caballero and I. E. Grossmann, "Design of distillation sequences: from conventional to fully thermally coupled distillation systems", *Computers & Chemical Engineering* 28, 11 (2004), pages 2307-2329.
