# Cyclic scheduling of furnaces with decaying performance

Furnaces turn several feeds into valuable products. While a furnace runs, it gets dirty and converts less and less, until it is cleaned. The furnaces repeat the same cycle again and again. Decide which furnace processes which feed, in how many runs and for how long, so that the plant earns as much as possible per day.

These are the instances `csched1` [1], `csched2` [2] and `csched2a` [3] of MINLPLib. The problem is from a paper by Jain and Grossmann [4].

## Formulation

**Sets**

- $`f \in F`$: furnaces
- $`j \in J`$: feeds
- $`n \in N = \{1, \dots, \overline{n}\}`$: numbers of runs in a cycle
- $`k \in K`$: tangents of the profit curve

**Parameters**

- $`\tau_{fj}`$: days to clean the furnace before a run (`changeover` in the code)
- $`s_{fj}`$: tons processed in a day (`speed`)
- $`c_{fj}`$: part of the feed that the furnace converts at any time (`lasting`)
- $`a_{fj}`$, $`b_{fj}`$: part that a clean furnace converts in addition, and how fast it fades (`fading` and `decay`). After $`d`$ days without cleaning, the furnace converts $`c_{fj} + a_{fj} e^{-b_{fj} d}`$.
- $`p_{fj}`$: value of a converted ton (`price`)
- $`g_{fj}`$: cost of a cleaning (`cleaning_cost`)
- $`L_j`$, $`U_j`$: least and most tons of the feed that are processed per day (`least_flow` and `most_flow`)
- $`\overline{d}`$: most days of a feed in a furnace in one cycle (`most_days`)

**Counting per day instead of per cycle**

The profit per day is the profit of a cycle divided by its length. Both are unknown, so this is a ratio of variables, which makes the model nonconvex. If all variables are divided by the length of the cycle, the ratio disappears. The variables are then averages for one day.

**Variables**, all nonnegative

- $`y_{fjn} \in \{0, 1\}`$: 1 if furnace $`f`$ makes $`n`$ runs with feed $`j`$ in a cycle (`choose`)
- $`w`$: part of a cycle that is done in a day (`cycles`), so a cycle takes $`1 / w`$ days
- $`v_{fjn}`$: same as $`w`$ if $`y_{fjn} = 1`$, otherwise 0 (`active`)
- $`r_{fj}`$: number of runs in a day (`runs`), which is a fraction
- $`x_{fj}`$: part of a day that the furnace processes the feed (`busy`)
- $`h_{fj}`$: days that a clean furnace would need to convert as much of the fading part (`fresh`)

**The profit curve**

A run takes $`x / r`$ days, because all runs of a feed in a furnace are equally long. For all runs together, the fading part is worth

```math
h = \frac{r}{b} \left( 1 - e^{-b x / r} \right)
```

days of a clean furnace. This is a concave function of $`r`$ and $`x`$ together, so each of its tangents lies above it. The model replaces the function with 200 tangents, one for each length $`d_k`$ of a run (`length`) from 0.3 days to the longest possible one. On runs with exactly this length, a tangent is exact.

**Model**

```math
\begin{aligned}
\max \quad & \sum_{f \in F} \sum_{j \in J} \left( p_{fj} s_{fj} \left( c_{fj} x_{fj} + a_{fj} h_{fj} \right) - g_{fj} r_{fj} \right) \\
\text{s.t.} \quad & \sum_{n \in N} y_{fjn} \le 1 && \forall f \in F, j \in J \\
& w - \overline{w} (1 - y_{fjn}) \le v_{fjn} \le \overline{w} y_{fjn} && \forall f \in F, j \in J, n \in N \\
& \sum_{n \in N} v_{fjn} \le w && \forall f \in F, j \in J \\
& r_{fj} = \sum_{n \in N} n \, v_{fjn} && \forall f \in F, j \in J \\
& x_{fj} \le \overline{d} \sum_{n \in N} v_{fjn} && \forall f \in F, j \in J \\
& \sum_{j \in J} \left( x_{fj} + \tau_{fj} r_{fj} \right) \le 1 && \forall f \in F \\
& L_j \le \sum_{f \in F} s_{fj} x_{fj} \le U_j && \forall j \in J \\
& b_{fj} h_{fj} \le \left( 1 - (1 + b_{fj} d_k) e^{-b_{fj} d_k} \right) r_{fj} + b_{fj} e^{-b_{fj} d_k} x_{fj} && \forall f \in F, j \in J, k \in K
\end{aligned}
```

The constraints say, in order:

1. A furnace has at most one number of runs for each feed.
2. and 3. $`v_{fjn}`$ is the product of $`w`$ and $`y_{fjn}`$.
4. The runs in a day follow from the number of runs in a cycle.
5. A furnace only processes a feed if it has a run for it, and not for too long.
6. Runs and cleanings fit into the day.
7. The plant processes enough of each feed, but not more than arrives.
8. These are the tangents of the profit curve.

The code computes the limit $`\overline{w}`$ from the data. Every feed needs a certain part of the furnace time, and only the rest is left for cleanings. Each cycle has at least one cleaning for each feed, so the cycle can't be too short.

The model is linear, so CPLEX can prove the optimum. Its value is an upper bound for the profit. The code computes the exact profit of the solution, which is at most 0.01% lower.

## Run it

```bash
uv run python minlplib/furnace_scheduling/gamspy_model.py            # csched1
uv run python minlplib/furnace_scheduling/gamspy_model.py csched2
uv run python minlplib/furnace_scheduling/gamspy_model.py csched2a
```

`csched1` fits the demo license, and the other two need a full license. The numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

CPLEX proved that the solutions are optimal, up to the 0.01% of the tangents.

| Instance | Furnaces | Feeds | Most runs | Variables | Constraints | Profit per day | With the source's constant | Reference value | Type |
|---|---|---|---|---|---|---|---|---|---|
| `csched1` | 1 | 3 | 20 | 130 | 739 | 30,639 | 30,639 | 30,639 [1] | Published |
| `csched2` | 4 | 7 | 10 | 645 | 6,290 | **166,322** | 166,102 | 166,102 [2] | Published |
| `csched2a` | 4 | 7 | 4 | 309 | 5,954 | **165,920** | 165,399 | 165,399 [3] | Published |

MINLPLib minimizes the negative of the profit, so its values are negative.

For two instances, our profit is higher than the published one. The source avoids a division by zero by counting 0.01 runs for each feed that a furnace doesn't process. These runs take time for cleaning, so the furnaces lose a little time for nothing. Our model doesn't need this constant. If we add it, we get the published values, and the test checks both. In `csched1`, the only furnace processes every feed, so the constant has no effect.

## Source

- **Problem:** Jain and Grossmann [4]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`csched`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_csched.html) in the GAMS Model Library with its files `csched1.inc` and `csched2.inc`, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`csched1`](https://www.minlplib.org/csched1.html).
2. MINLPLib, instance [`csched2`](https://www.minlplib.org/csched2.html).
3. MINLPLib, instance [`csched2a`](https://www.minlplib.org/csched2a.html).
4. V. Jain and I. E. Grossmann, "Cyclic Scheduling of Continuous Parallel Units with Decaying Performance", *AIChE Journal* 44, 7 (1998), pages 1623-1636.
