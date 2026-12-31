# Unit commitment

Power plants must meet the demand of every hour of a day. Which plants should run in which hours, and how much power should each one produce, so that the total cost is as low as possible?

- **Thermal units** burn fuel. They have a smallest power, starts cost money, and they can't change their power quickly. After a start or a stop, they must stay on or off for some hours.
- **Hydro units** use the water of a basin. They have no costs, but only a limited amount of water.

## Formulation

**Sets**

- $`i \in I`$: thermal units
- $`h \in H`$: hydro units, only in some of the problems
- $`t \in T`$: hours

**Parameters**

- $`d_t`$: demand (`demand` in the code)
- $`a_i, b_i, c_i`$: the cost of power $`p`$ is $`a_i p^2 + b_i p + c_i`$ for each hour (`quadratic`, `linear` and `constant` in the code)
- $`f_i`$: cost of a start (`start_cost` in the code)
- $`l_i, u_i`$: smallest and largest power (`min_power` and `max_power` in the code)
- $`r^+_i, r^-_i`$: largest increase and decrease of the power in an hour (`ramp_up` and `ramp_down` in the code)
- $`\tau^+_i, \tau^-_i`$: shortest times on and off (`min_up` and `min_down` in the code)
- $`e_h`$: power for one unit of water (`efficiency` in the code)
- $`w_{ht}`$: new water in the basin (`water_in` in the code)
- $`q_h, z_h`$: limits for used and spilled water (`max_flow` and `max_spill` in the code)
- $`v^-_h, v^+_h`$: limits for the water in the basin (`min_volume` and `max_volume` in the code)

**Variables**

- $`x_{it} \in \{0, 1\}`$: 1 if a unit is on (`on` in the code)
- $`y^+_{it}, y^-_{it} \in \{0, 1\}`$: 1 if a unit starts or stops (`start` and `stop` in the code)
- $`p_{it} \ge 0`$: power (`produce` in the code)
- $`k_{it} \ge 0`$: quadratic part of the cost (`square_cost` in the code)
- $`g_{ht}, s_{ht} \ge 0`$: used and spilled water (`flow` and `spill` in the code)
- $`v_{ht}`$: water in the basin at the end of the hour (`stored` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{i,t} (k_{it} + b_i p_{it} + c_i x_{it} + f_i y^+_{it}) \\
\text{s.t.}\quad & a_i p_{it}^2 \le k_{it} x_{it} && i \in I,\ t \in T \\
& \sum_i p_{it} + \sum_h e_h g_{ht} = d_t && t \in T \\
& x_{it} - x_{i,t-1} = y^+_{it} - y^-_{it} && i \in I,\ t \in T \\
& \sum_{t - \tau^+_i < r \le t} y^+_{ir} \le x_{it} && i \in I,\ t \in T \\
& \sum_{t - \tau^-_i < r \le t} y^-_{ir} \le 1 - x_{it} && i \in I,\ t \in T \\
& l_i x_{it} \le p_{it} \le u_i x_{it} && i \in I,\ t \in T \\
& p_{it} - p_{i,t-1} \le r^+_i x_{i,t-1} + l_i y^+_{it} && i \in I,\ t \in T \\
& p_{i,t-1} - p_{it} \le r^-_i x_{it} + l_i y^-_{it} && i \in I,\ t \in T \\
& v_{ht} = v_{h,t-1} + w_{ht} - g_{ht} - s_{ht} && h \in H,\ t \in T \\
& v^-_h \le v_{ht} \le v^+_h,\quad g_{ht} \le q_h,\quad s_{ht} \le z_h && h \in H,\ t \in T
\end{aligned}
```

- **Before the first hour:** the files say for how long each unit was on or off, and with which power. So $`x_{i0}`$, $`p_{i0}`$ and $`v_{h0}`$ are known. Some units must stay on or off in the first hours because of this.
- **Starts and stops:** in its first and its last hour, a unit has its smallest power. The files have no other limits for them, and [the authors' software](https://gitlab.com/smspp/ucblock/-/blob/develop/include/ThermalUnitBlock.h) uses the same rule in this case.
- **Quadratic cost:** with $`x_{it} = 1`$, the first constraint gives the usual cost, and with $`x_{it} = 0`$, there is no power. For values in between, the cost is higher than $`a_i p_{it}^2`$, which gives the solver a much better lower bound. It is called a *perspective reformulation*. If the objective has $`a_i p_{it}^2`$ directly instead, CPLEX doesn't prove the optimum of `20_10_1_w` within four minutes. With this constraint, it does.
- **Minimum times:** a unit that starts in hour $`t`$ is on for at least $`\tau^+_i`$ hours, and hour $`t`$ is one of them. It's the same for the time off.

## Run it

```bash
uv run python or_library/unit_commitment/gamspy_model.py              # 10_0_1_w, 10 thermal units
uv run python or_library/unit_commitment/gamspy_model.py 20_0_1_w     # 20 thermal units
uv run python or_library/unit_commitment/gamspy_model.py 20_10_1_w    # 20 thermal and 10 hydro units
```

A name has the number of thermal units, the number of hydro units and a running number. None of the problems fits the demo license, because it allows only 1,000 constraints for nonlinear models.

The model names CPLEX as its solver, because it can prove optimality for this type of model.

## Data

There are 54 problems with 24 hours each. They have 10 to 200 thermal units, and 12 of them also have 10 to 100 hydro units. The file format also has a spinning reserve, start costs that depend on the time off, and connected basins. None of the files uses them, so the model leaves them out, and the loader checks this.

**Limits of the hydro units:** the description of the format calls the fourth and fifth number of a hydro unit the most used and the most spilled water. The model follows it. But in all files, the fourth number is the fifth one times the efficiency, so it could also be the largest power. For the two hydro problems in the table, this would change the cost by less than 1.

## Results

CPLEX solved all problems in this table to proven optimality. We found no published costs for single problems. The costs are rounded, because the solver's accuracy for this type of constraint is about 1.

| Problem | Thermal | Hydro | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `10_0_1_w` | 10 | 0 | 1,200 | 1,944 | 1,944,846 | 1,944,846 | Proven |
| `10_0_2_w` | 10 | 0 | 1,200 | 1,944 | 1,356,733 | 1,356,733 | Proven |
| `10_0_3_w` | 10 | 0 | 1,200 | 1,944 | 1,853,654 | 1,853,654 | Proven |
| `10_0_4_w` | 10 | 0 | 1,200 | 1,944 | 1,897,330 | 1,897,330 | Proven |
| `10_0_5_w` | 10 | 0 | 1,200 | 1,944 | 1,956,871 | 1,956,871 | Proven |
| `20_0_1_w` | 20 | 0 | 2,400 | 3,864 | 3,007,042 | 3,007,042 | Proven |
| `20_0_2_w` | 20 | 0 | 2,400 | 3,864 | 3,958,447 | 3,958,447 | Proven |
| `20_10_1_w` | 20 | 10 | 3,120 | 4,104 | 2,871,987 | 2,871,987 | Proven |
| `20_10_2_w` | 20 | 10 | 3,120 | 4,104 | 2,976,928 | 2,976,928 | Proven |

**Larger problem:** for `50_0_1_w` with 50 thermal units, CPLEX stopped after 30 minutes with a cost of 8,560,986 and a lower bound of 8,555,459, a gap of 0.06%. This problem has 6,000 variables and 9,624 constraints.

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/unitinfo.html), under the [MIT license](../DATA_LICENSE). A. Frangioni contributed them. The authors also have [a page about them](https://commalab.di.unipi.it/datasets/UC).
- **Minimum times and ramps:** A. Frangioni and C. Gentile, ["Solving nonlinear single-unit commitment problems with ramping constraints"](https://doi.org/10.1287/opre.1060.0309), *Operations Research* 54(4) (2006), 767–775. The description of the file format also names this paper.
- **Hydro units:** A. Frangioni, C. Gentile and F. Lacalandra, ["Solving unit commitment problems with general ramp constraints"](https://doi.org/10.1016/j.ijepes.2007.10.003), *International Journal of Electrical Power & Energy Systems* 30(5) (2008), 316–326.
- **Starts, stops and quadratic cost:** T. Bacci, A. Frangioni, C. Gentile and K. Tavlaridis-Gyparakis, ["New mixed-integer nonlinear programming formulations for the unit commitment problems with ramping constraints"](https://doi.org/10.1287/opre.2023.2435), *Operations Research* 72(5) (2024), 2153–2167.
