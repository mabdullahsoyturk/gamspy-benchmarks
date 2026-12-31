# Packing ellipsoids in a smallest box

Some ellipsoids have to be packed into a box. They can be rotated in any direction, but they must not overlap. Find the box with the least volume.

This problem is also in MINLPLib, as the instances `kall_ellipsoids` [1]. It is from Kallrath [2].

## Formulation

**Sets**

- $`I`$: ellipsoids
- $`K`$: the three axes of an ellipsoid
- $`D = \{x, y, z\}`$: directions of the box

**Parameters**

- $`r_{ik}`$: half the length of an axis (`radius` in the code)
- $`u_d`$: largest side of the box (`largest`)

**Variables**

- $`s_d \in [0, u_d]`$: side of the box (`side`)
- $`c_{id}`$: center of an ellipsoid (`center`)
- $`a_{ikd} \in [-1, 1]`$: direction of an axis (`axis`)
- $`h_{id}`$: how far an ellipsoid reaches from its center in direction $`d`$ (`reach`)
- $`n_{ijd} \in [-1, 1]`$: direction across a plane between two ellipsoids (`across`)
- $`p_{ij}, q_{ij}`$: how far $`i`$ and $`j`$ reach towards this plane (`first_reach`, `second_reach`)

The reaches $`h_{id}`$, $`p_{ij}`$ and $`q_{ij}`$ are at least half as long as the shortest axis.

**Model**

```math
\begin{aligned}
\min \quad & \prod_{d \in D} s_d \\
\text{s.t.} \quad & \sum_{d \in D} a_{ikd} a_{ild} = \begin{cases} 1 & k = l \\ 0 & k \ne l \end{cases} && \forall i,\ k \le l \\
& h_{id}^2 = \sum_{k \in K} (r_{ik} a_{ikd})^2 && \forall i, d \\
& h_{id} \le c_{id} \le s_d - h_{id} && \forall i, d \\
& \sum_{d \in D} n_{ijd}^2 = 1 && \forall i < j \\
& p_{ij}^2 = \sum_{k \in K} \Big( r_{ik} \sum_{d \in D} a_{ikd} n_{ijd} \Big)^2 && \forall i < j \\
& q_{ij}^2 = \sum_{k \in K} \Big( r_{jk} \sum_{d \in D} a_{jkd} n_{ijd} \Big)^2 && \forall i < j \\
& \sum_{d \in D} n_{ijd} (c_{jd} - c_{id}) \ge p_{ij} + q_{ij} && \forall i < j
\end{aligned}
```

The constraints say, in order:

1. The directions of the axes have length 1 and right angles.
2. The axes give the reach in each direction of the box.
3. The ellipsoids are in the box.
4. The direction across the plane has length 1.
5. The axes give the reach of the first ellipsoid towards the plane
6. and of the second one.
7. In this direction, the centers are at least as far apart as both reaches together. So a plane fits between the ellipsoids.

There are many local optima. The code solves the model from 100 random starts with CONOPT and keeps the best solution.

## Run it

```bash
uv run python minlplib/ellipsoids_in_box/gamspy_model.py                        # kall_ellipsoids_tc02b
uv run python minlplib/ellipsoids_in_box/gamspy_model.py kall_ellipsoids_tc05a
```

All instances fit the demo license.

There is no `instances.csv`, because an instance only has a few numbers. They are in [data_loader.py](data_loader.py).

## Results

CONOPT only finds local optima.

| Instance | Ellipsoids | Variables | Constraints | Volume | Reference value | Type |
|---|---|---|---|---|---|---|
| `kall_ellipsoids_tc02b` | 2 | 38 | 34 | 32.4 | 32.4 [1] | Published |
| `kall_ellipsoids_tc03c` | 3 | 63 | 57 | 35.64096 | 35.64096 [2] | Published |
| `kall_ellipsoids_tc02c` | 2 | 38 | 34 | 74.57469 | 75.33625 [2] | Published |
| `kall_ellipsoids_tc05a` | 5 | 128 | 115 | 38.47031 | 39.28794 [2] | Published |

`kall_ellipsoids_tc02c` isn't in MINLPLib. For the last two instances, our boxes are smaller than the published ones. For `kall_ellipsoids_tc05a`, MINLPLib lists 39.39785 [1]. The paper also has smallest sides of the box for `kall_ellipsoids_tc02c`. The model leaves them out, but our box is larger than them. A test checks many points on each ellipsoid: they are in the box and outside of the other ellipsoids. This check doesn't use the planes of the model.

**Why the value of `kall_ellipsoids_tc03c` on MINLPLib is higher**

For `kall_ellipsoids_tc03c`, MINLPLib lists 36.45356 as the best value, and one solver even proved it. But its file has a mistake in the equations `e168` to `e170`. They should have the square of a sum, as in constraint 5 and in formula (2.36) of the paper. Instead, they have the sum of the squares. Both are the same if the ellipsoids are parallel to the sides of the box, but not in general. Our solution satisfies all other equations and bounds of the file.

## Source

- **Problem and data:** the paper of Kallrath [2], table 3. It is on the author's [website](https://josefkallrath.github.io/files/Kallrath2015-ellipsoid.pdf). Only the axes and the largest sides of the boxes are used here. The paper states no license.

References:

1. MINLPLib, instances [`kall_ellipsoids_tc02b`](https://www.minlplib.org/kall_ellipsoids_tc02b.html), [`kall_ellipsoids_tc03c`](https://www.minlplib.org/kall_ellipsoids_tc03c.html) and [`kall_ellipsoids_tc05a`](https://www.minlplib.org/kall_ellipsoids_tc05a.html).
2. J. Kallrath, "Packing ellipsoids into volume-minimizing rectangular boxes", *Journal of Global Optimization* 67 (2017), 151–185.
