# Safety layout

A plant has several rectangular units. Each unit has a safe point where it should be, and it costs money to place it somewhere else. The distance between two units also costs money. The units can't overlap or be turned. Find the cheapest layout.

These are the instances `slay` of MINLPLib [1]. The problem is from the thesis of Sawaya [2]. The problem in [constrained_layout](../constrained_layout/README.md) is similar, but there the units have to be inside circles and have no safe points.

## Formulation

**Sets**

- $`i, j \in I`$: units
- $`d \in D = \{x, y\}`$: directions

**Parameters**

- $`s_{id}`$: size of the unit (`size` in the code)
- $`t_{id}`$: safe point of the unit (`safe_point`)
- $`m_i`$: cost for the squared distance to the safe point (`moving_cost`)
- $`c_{ij}`$: cost for a distance of 1 between two units (`connection_cost`)
- $`A`$: length and width of the area, 30 for up to six units and 40 for more (`data.area`)

**Variables**

- $`s_{id} / 2 \le p_{id} \le A - s_{id} / 2`$: center of the unit (`place`)
- $`\delta_{ijd} \ge 0`$: distance of two centers in one direction (`distance`)
- $`b_{ijd} \in \{0, 1\}`$: 1 if unit $`i`$ ends before unit $`j`$ starts (`before`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i < j} c_{ij} \sum_{d \in D} \delta_{ijd} + \sum_{i \in I} m_i \sum_{d \in D} (p_{id} - t_{id})^2 \\
\text{s.t.} \quad & \delta_{ijd} \ge | p_{id} - p_{jd} | && \forall i < j,\ d \in D \\
& p_{id} + \frac{s_{id}}{2} \le p_{jd} - \frac{s_{jd}}{2} + A (1 - b_{ijd}) && \forall i \ne j,\ d \in D \\
& \sum_{d \in D} (b_{ijd} + b_{jid}) = 1 && \forall i < j
\end{aligned}
```

The constraints say, in order:

1. The distance is measured in both directions separately. The code has two linear constraints for this.
2. If $`b_{ijd}`$ is 1, unit $`i`$ ends before unit $`j`$ starts. If it is 0, the constraint always holds, because all units are inside the area.
3. One of two units is before the other in one direction, so they don't overlap.

## Run it

```bash
uv run python minlplib/safety_layout/gamspy_model.py            # slay05m
uv run python minlplib/safety_layout/gamspy_model.py slay10m
```

All instances fit the demo license. They use the first 4 to 10 units of the same list, which is in the folder [data](data), so there is no `instances.csv`.

## Results

CPLEX proved that all these solutions are optimal.

| Instance | Units | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|
| `slay04m` | 4 | 44 | 54 | 9,859.66 | 9,859.66 [1] | Published |
| `slay05m` | 5 | 70 | 90 | 22,664.68 | 22,664.68 [1] | Published |
| `slay10m` | 10 | 290 | 405 | 129,579.88 | 129,579.88 [1] | Published |

MINLPLib also has the instances `slay04h` to `slay10h`. They are the same problems with another formulation, which has more variables.

## Source

- **Problem:** Sawaya [2]. We had no access to the thesis, so the problem definition is the description and the equations in the files below.
- **Data:** the files `SLay04M.gms` to `SLay10M.gms` in [`slay_gms.zip`](https://web.archive.org/web/20120717094254/http://egon.cheme.cmu.edu/IBM/files/SLay/slay_gms.zip) of the CMU-IBM project, in the Internet Archive. They state no license. Only the numbers are used here, and the model is written from the problem definition. The files call the problem "Safety Layout", but they don't explain it, so the meaning of the safe points is our reading of the name.

References:

1. MINLPLib, instances [`slay04m`](https://www.minlplib.org/slay04m.html), [`slay05m`](https://www.minlplib.org/slay05m.html) and [`slay10m`](https://www.minlplib.org/slay10m.html).
2. N. W. Sawaya, "Reformulations, relaxations and cutting planes for generalized disjunctive programming", PhD thesis, Carnegie Mellon University (2006).
