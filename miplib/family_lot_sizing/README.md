# Lot sizing with product families

A factory makes many items on one machine. The demand of each item is known for each period. Before an item can be made in a period, the machine needs a setup for the item, and a setup for the family of the item. All items of a family share the family setup. Setups cost money and use some of the capacity. So it is good to make larger lots, but then the items stay in stock longer, which also costs money. Decide how much to make of each item in each period, so that the total cost is as small as possible and all demand is met in time.

A. L. Arias and R. A. Gatica compared formulations for this problem [1], and sent their instances to MIPLIB 2017 [2, 3].

## Formulation

**Sets**

- $`I`$: items
- $`T`$: periods
- $`K`$: families. $`k(i)`$ is the family of item $`i`$ (`of`).

**Parameters**

- $`d_{is}`$: demand of the item in period $`s`$ (`demand`)
- $`C_t`$: capacity of the period (`capacity`). Each unit of each item needs one unit of it.
- $`a_i`$, $`A_k`$: capacity that a setup needs (`item_time`, `family_time`)
- $`c_i`$, $`F_k`$: cost of a setup (`item_cost`, `family_cost`)
- $`h_i`$: cost of a unit in stock for one period (`holding_cost`)
- $`M = 100{,}000`$: cost of a unit of overtime

**Variables**

- $`x_{its} \ge 0`$, for $`t \le s`$: share of the demand of period $`s`$ that is made in period $`t`$ (`share`)
- $`y_{it} \in \{0, 1\}`$: 1 if there is a setup for the item (`item_setup`)
- $`z_{kt} \in \{0, 1\}`$: 1 if there is a setup for the family (`family_setup`)
- $`o_t \ge 0`$: overtime

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i,t} c_i y_{it} + \sum_{k,t} F_k z_{kt} + \sum_{i,\, t \le s} h_i (s - t) d_{is} x_{its} + M \sum_{t} o_t \\
\text{s.t.} \quad & \sum_{t \le s} x_{its} = 1 && \forall i, s \text{ with } d_{is} > 0 \\
& x_{its} \le y_{it} && \forall i, t \le s \text{ with } d_{is} > 0 \\
& y_{it} \le z_{k(i)t} && \forall i, t \\
& \sum_{i,\, s \ge t} d_{is} x_{its} + \sum_{i} a_i y_{it} + \sum_{k} A_k z_{kt} \le C_t + o_t && \forall t
\end{aligned}
```

The constraints say, in order: all demand is met, an item needs a setup, a setup of an item needs a setup of its family, and the capacity is large enough.

The problem has no overtime. We added it, so that each step of the method below has a solution. It is so expensive that the final plans don't use any.

The model has one constraint $`x_{its} \le y_{it}`$ for each pair of periods. In our formulation, one constraint for each item and period would make it smaller. But then the linear relaxation is much weaker, because the solver could use a small part of a setup for a large lot.

## Solving it in steps

For the instances of MIPLIB, CPLEX found no plan in a minute, or only bad ones. So the code solves many smaller problems:

1. **Relax and fix.** First solve the linear relaxation. Then make the setups of the first four periods binary, while all later ones can be fractional. Solve this, fix the setups of the first period, move the four periods one step ahead, and repeat. In this step, overtime only costs 20,000. With the high cost, CPLEX has more trouble finding good plans.
2. **Improve.** Start with this plan and fix all setups, except for three random families. Solve this, and repeat with other families. Each third time, seven periods in a row are free instead, for all families.

Each solve has a limit for the work of CPLEX and not for the time, so the results don't depend on how fast the computer is.

In the first two solves of step 1, no setup is fixed. They are relaxations of the whole problem, so their lower bounds are also valid for it.

## Run it

```bash
uv run python miplib/family_lot_sizing/gamspy_model.py                 # 40_24_10_7
uv run python miplib/family_lot_sizing/gamspy_model.py 50_24_8_8
uv run python miplib/family_lot_sizing/gamspy_model.py 40_24_10_7 10   # only 10 improvements
```

A name has the number of items, periods and families, and a counter. The code downloads the instances when they are first used. All of them need a full license.

## Results

Our plans are 0.4% and 1.0% more expensive than the best known ones. They use no overtime.

| Instance | MIPLIB | Variables | Constraints | Cost | Reference value | Type | Solver | Status |
|---|---|---|---|---|---|---|---|---|
| `40_24_10_7` | `cmflsp40-24-10-7` | 12,958 | 13,599 | 51,860,148.41 | 51,664,409.27 [2] | Published | CPLEX | Solved in steps, at least 50,407,308.64 |
| `50_24_8_8` | `cmflsp50-24-8-8` | 16,024 | 16,928 | 56,335,168.05 | 55,789,389.89 [3] | Published | CPLEX | Solved in steps, at least 54,670,778.74 |

The gaps to our own lower bounds are 2.8% and 3.0%. For `40_24_10_7`, we also gave the whole model to CPLEX with our plan as a start and a time limit of 30 minutes. It found no better plan, but raised the lower bound to 51,187,222.03. That leaves a gap of 1.3%. MIPLIB lists both instances as easy, which means that a solver can prove the best value within an hour.

## Source

- **Problem:** the slides of the authors [1]. They compare three formulations. Ours is the one that they call MF-ARBNET, with overtime added. The files on MIPLIB use another one of them (MF-EXREQ). Both have the same binaries, and their linear relaxations give the same bound: 50,407,308.64 for `40_24_10_7`.
- **Data:** the files that the authors sent to MIPLIB 2017 [2]. The description there only says "cc-license", and not which one. So the data is not in this repo, and [instances.csv](instances.csv) has the link to all 360 instances.

References:

1. A. L. Arias and R. A. Gatica, "A comparative analysis of MILP formulations for the multi-family capacitated lot-sizing problem (MFCLSP)", slides, INFORMS Annual Meeting, 2016. They are in the [files that they sent to MIPLIB](https://git.zib.de/miplib2017/submissions/-/tree/master/Andrea_Arias/models).
2. MIPLIB 2017, instance [`cmflsp40-24-10-7`](https://miplib.zib.de/instance_details_cmflsp40-24-10-7.html).
3. MIPLIB 2017, instance [`cmflsp50-24-8-8`](https://miplib.zib.de/instance_details_cmflsp50-24-8-8.html).
