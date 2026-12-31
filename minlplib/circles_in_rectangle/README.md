# Cutting circles from a smallest rectangle

Some circles with given radii have to be cut from a rectangular plate. Find the smallest rectangle that they fit into, so that the waste is least. The rectangle can't be larger than a given plate.

These are the instances `kall_congruentcircles`, `kall_circles` and `kall_diffcircles` of MINLPLib [1]. The problem is from Kallrath [2].

## Formulation

**Sets**

- $`I`$: circles
- $`D = \{\text{width}, \text{length}\}`$: directions

**Parameters**

- $`r_i`$: radius of a circle (`radius` in the code)
- $`u_d`$: side of the plate (`plate`)

**Variables**

- $`c_{id} \in [r_i, u_d - r_i]`$: center of a circle (`center`)
- $`s_d \in [2 \max_i r_i, u_d]`$: side of the rectangle (`side`)

**Model**

```math
\begin{aligned}
\min \quad & \prod_{d \in D} s_d - \pi \sum_{i \in I} r_i^2 \\
\text{s.t.} \quad & c_{id} + r_i \le s_d && \forall i, d \\
& \sum_{d \in D} (c_{id} - c_{jd})^2 \ge (r_i + r_j)^2 && \forall i < j
\end{aligned}
```

The objective is the area of the rectangle without the circles. The constraints say, in order:

1. The circles are inside the rectangle.
2. Two circles don't overlap: their centers are at least as far apart as the sum of their radii.

The second constraint isn't convex, so there are many local optima. The code solves the model from 200 random starts with CONOPT and keeps the best solution.

## Run it

```bash
uv run python minlplib/circles_in_rectangle/gamspy_model.py                       # kall_congruentcircles_c31
uv run python minlplib/circles_in_rectangle/gamspy_model.py kall_diffcircles_5b
```

All instances fit the demo license.

There is no `instances.csv`, because an instance only has a few numbers. They are in [data_loader.py](data_loader.py).

## Results

CONOPT only finds local optima, but the best ones are the same as the published values.

| Instance | Circles | Variables | Constraints | Waste | Reference value | Type |
|---|---|---|---|---|---|---|
| `kall_congruentcircles_c31` | 3 | 8 | 9 | 0.643806 | 0.643806 [1] | Published |
| `kall_congruentcircles_c32` | 3 | 8 | 9 | 1.375856 | 1.375856 [1] | Published |
| `kall_congruentcircles_c41` | 4 | 10 | 14 | 0.858407 | 0.858407 [1] | Published |
| `kall_congruentcircles_c51` | 5 | 12 | 20 | 1.073009 | 1.073009 [1] | Published |
| `kall_congruentcircles_c72` | 7 | 16 | 35 | 1.966314 | 1.966314 [1] | Published |
| `kall_circles_c6a` | 7 | 16 | 35 | 2.111715 | 2.111715 [1] | Published |
| `kall_circles_c8a` | 9 | 20 | 54 | 2.540919 | 2.540919 [1] | Published |
| `kall_diffcircles_5b` | 5 | 12 | 20 | 5.116179 | 5.116179 [1] | Published |

For `kall_diffcircles_5b`, table 3 of the paper lists the radius 0.5 for the last circle, and MINLPLib uses it, too. But the results in this table, an area of 28.41 and a waste of 6.357, belong to a radius of 1.3: our model gives them with this radius and 5,000 random starts. With 0.5, the area is only 22.65.

Random starts didn't find the published values of the larger instances from `kall_diffcircles_7` to `kall_diffcircles_10`.

## Source

- **Problem and data:** the paper of Kallrath [2], tables 1 to 3 and the text above them. It is on the author's [website](https://josefkallrath.github.io/files/Kallrath2009.pdf), © Springer. Only the radii and the sizes of the plates are used here.

References:

1. MINLPLib, instances [`kall_congruentcircles_c31`](https://www.minlplib.org/kall_congruentcircles_c31.html), [`kall_diffcircles_5b`](https://www.minlplib.org/kall_diffcircles_5b.html) and others.
2. J. Kallrath, "Cutting circles and polygons from area-minimizing rectangles", *Journal of Global Optimization* 43 (2009), 299–328.
