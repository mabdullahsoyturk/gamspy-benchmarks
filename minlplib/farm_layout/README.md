# Farm layout

A farm needs some rectangular fields. The area of each field is given, but not its shape. Place the fields next to each other without overlap, so that the fence around the whole rectangular farm is as short as possible.

These are the instances `flay` of MINLPLib [1]. The problem is from the thesis of Sawaya [2].

## Formulation

**Sets**

- $`I`$: fields
- $`D = \{x, y\}`$: directions

**Parameters**

- $`a_i`$: least area of a field (`area` in the code)
- $`\ell`$: least side of a field (`least_side`)
- $`u`$: largest side of the farm (`most_side`)

**Variables**

- $`f_d \in [0, u]`$: side of the farm (`farm`)
- $`p_{id} \ge 0`$: where a field starts (`start`)
- $`s_{id} \in [\ell, u]`$: side of a field (`side`)
- $`b_{ijd} \in \{0, 1\}`$: 1 if field $`i`$ ends before field $`j`$ starts (`before`)

**Model**

```math
\begin{aligned}
\min \quad & 2 (f_x + f_y) \\
\text{s.t.} \quad & p_{id} + s_{id} \le f_d && \forall i, d \\
& s_{ix} s_{iy} \ge a_i && \forall i \\
& f_x f_y \ge \sum_{i \in I} a_i \\
& p_{id} + s_{id} \le p_{jd} + u (1 - b_{ijd}) && \forall i \ne j,\ d \\
& \sum_{d \in D} (b_{ijd} + b_{jid}) = 1 && \forall i < j
\end{aligned}
```

The constraints say, in order:

1. All fields are inside the farm.
2. Each field is large enough.
3. The farm is as large as all fields together. This follows from the other constraints, but it makes the model stronger.
4. If $`b_{ijd}`$ is 1, field $`i`$ ends before field $`j`$ starts.
5. One of two fields is before the other in one direction, so they don't overlap.

The product of two positive sides is at least $`a_i`$ in a convex region, so CPLEX solves the model as a second-order cone problem with binary variables.

The source also limits each side to the area of the field divided by its least side. We leave it out, because a larger field can always be made smaller.

## Run it

```bash
uv run python minlplib/farm_layout/gamspy_model.py          # flay03
uv run python minlplib/farm_layout/gamspy_model.py flay06
```

All instances fit the demo license.

There is no `instances.csv`, because an instance only has a few numbers. They are in [data_loader.py](data_loader.py).

## Results

CPLEX proved that all these solutions are optimal.

| Instance | Fields | Variables | Constraints | Length of the fence | Reference value | Type |
|---|---|---|---|---|---|---|
| `flay02` | 2 | 14 | 12 | 37.9473 | 37.9473 [1] | Published |
| `flay03` | 3 | 26 | 25 | 48.9898 | 48.9898 [1] | Published |
| `flay04` | 4 | 42 | 43 | 54.4059 | 54.4059 [1] | Published |
| `flay05` | 5 | 62 | 66 | 64.4981 | 64.4981 [1] | Published |
| `flay06` | 6 | 86 | 94 | 66.9328 | 66.9328 [1] | Published |

MINLPLib has two versions of each instance, for example `flay02m` and `flay02h`. They are two ways to write the same problem.

## Source

- **Problem:** the description in Pyomo's example, which follows Sawaya [2]. The original files of the CMU-IBM collection are only in the Internet Archive.
- **Data:** the example [`farm_layout`](https://github.com/Pyomo/pyomo/blob/main/examples/gdp/farm_layout/farm_layout.py) of Pyomo, which has a [3-clause BSD license](DATA_LICENSE). Only the numbers are used here.

References:

1. MINLPLib, instances [`flay02m`](https://www.minlplib.org/flay02m.html) to [`flay06m`](https://www.minlplib.org/flay06m.html).
2. N. W. Sawaya, "Reformulations, relaxations and cutting planes for generalized disjunctive programming", PhD thesis, Carnegie Mellon University (2006).
