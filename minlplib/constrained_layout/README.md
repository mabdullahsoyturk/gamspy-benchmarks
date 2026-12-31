# Constrained layout

Some rectangles have to be placed inside given circles. Each rectangle is in one circle, and no two rectangles overlap. A pair of rectangles costs a given amount for each unit of distance between their centers. Find the cheapest layout.

These are the instances `clay` of MINLPLib [1]. The problem is from the thesis of Sawaya [2].

## Formulation

**Sets**

- $`I`$: rectangles
- $`C`$: circles
- $`D = \{x, y\}`$: directions
- $`K = \{-1, 1\}^2`$: corners of a rectangle. The code has a parameter `side` for the signs $`k_d`$.

**Parameters**

- $`s_{id}`$: size of a rectangle (`size` in the code)
- $`m_{cd}`$ and $`r_c`$: center and radius of a circle (`center` and `radius`)
- $`w_{ij}`$: cost for a distance of 1 between two rectangles (`weight`)
- $`\ell_{id}`$ and $`u_{id}`$: least and largest position in the smallest box around all circles (`low` and `high`)
- $`F_{ic}`$: largest squared distance from the center of the circle to a corner in this box (`farthest`)

**Variables**

- $`p_{id} \in [\ell_{id}, u_{id}]`$: center of a rectangle (`place`)
- $`\delta_{ijd} \ge 0`$: distance of two centers in one direction (`distance`)
- $`b_{ijd} \in \{0, 1\}`$: 1 if rectangle $`i`$ ends before rectangle $`j`$ starts (`before`)
- $`z_{ic} \in \{0, 1\}`$: 1 if the rectangle is in the circle (`chosen`)

**Model**

With $`g_{ijd} = (s_{id} + s_{jd}) / 2`$, the model is:

```math
\begin{aligned}
\min \quad & \sum_{i < j} \sum_{d \in D} w_{ij} \delta_{ijd} \\
\text{s.t.} \quad & \delta_{ijd} \ge | p_{id} - p_{jd} | && \forall i < j,\ d \\
& p_{id} + g_{ijd} \le p_{jd} + (u_{id} + g_{ijd} - \ell_{jd}) (1 - b_{ijd}) && \forall i \ne j,\ d \\
& \sum_{d \in D} (b_{ijd} + b_{jid}) = 1 && \forall i < j \\
& \sum_{c \in C} z_{ic} = 1 && \forall i \\
& \sum_{d \in D} \left( p_{id} + k_d \frac{s_{id}}{2} - m_{cd} \right)^2 \le r_c^2 + F_{ic} (1 - z_{ic}) && \forall i, c,\ k \in K
\end{aligned}
```

The constraints say, in order:

1. The distance is measured in both directions separately. The code has two linear constraints for this.
2. If $`b_{ijd}`$ is 1, rectangle $`i`$ ends before rectangle $`j`$ starts.
3. One of two rectangles is before the other in one direction, so they don't overlap.
4. Each rectangle is in one circle.
5. All four corners are in the chosen circle. For the other circles, the constraint always holds.

## Run it

```bash
uv run python minlplib/constrained_layout/gamspy_model.py            # clay0203
uv run python minlplib/constrained_layout/gamspy_model.py clay0305
```

All instances fit the demo license.

There is no `instances.csv`, because all instances share a few numbers. They are in [data_loader.py](data_loader.py).

## Results

CPLEX proved that all these solutions are optimal.

| Instance | Rectangles | Circles | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `clay0203` | 3 | 2 | 30 | 54 | 41,573.26 | 41,573.26 [1] | Published |
| `clay0204` | 4 | 2 | 52 | 90 | 6,545.00 | 6,545.00 [1] | Published |
| `clay0205` | 5 | 2 | 80 | 135 | 8,092.50 | 8,092.50 [1] | Published |
| `clay0303` | 3 | 3 | 33 | 66 | 26,669.11 | 26,669.11 [1] | Published |
| `clay0304` | 4 | 3 | 56 | 106 | 40,262.39 | 40,262.39 [1] | Published |
| `clay0305` | 5 | 3 | 85 | 155 | 8,092.50 | 8,092.50 [1] | Published |

In three instances, the second circle has a radius of 5 instead of 10. They cost much more, because not all rectangles fit in the same circle. MINLPLib has two versions of each instance, for example `clay0203m` and `clay0203hfsg`. They are two ways to write the same problem.

## Source

- **Problem:** the description in Pyomo's example, which refers to Ruiz and Grossmann [3]. The original files of the CMU-IBM collection are only in the Internet Archive.
- **Data:** the example [`constrained_layout`](https://github.com/Pyomo/pyomo/blob/main/examples/gdp/constrained_layout/cons_layout_model.py) of Pyomo, which has a [3-clause BSD license](DATA_LICENSE). Only the numbers are used here.

References:

1. MINLPLib, instances [`clay0203m`](https://www.minlplib.org/clay0203m.html) to [`clay0305m`](https://www.minlplib.org/clay0305m.html).
2. N. W. Sawaya, "Reformulations, relaxations and cutting planes for generalized disjunctive programming", PhD thesis, Carnegie Mellon University (2006).
3. J. P. Ruiz and I. E. Grossmann, "A hierarchy of relaxations for nonlinear convex generalized disjunctive programming", *European Journal of Operational Research* 218, 1 (2012), pages 38-47.
