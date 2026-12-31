# Cutting circles and polygons from a smallest rectangle

Some circles and convex polygons have to be cut from a rectangular plate. The polygons can be rotated by any angle. Find the smallest rectangle that all objects fit into, so that the waste is least. The rectangle can't be larger than a given plate.

These are the instances `kall_circlespolygons` and `kall_circlesrectangles` of MINLPLib [1]. The problem is from Kallrath [2]. The problem with [circles only](../circles_in_rectangle/README.md) is a separate folder.

## Formulation

A circle is a single point with a radius around it. A polygon is given by its corners and has the radius 0. So both kinds of objects have the same constraints.

**Sets**

- $`I`$: objects, and $`P \subseteq I`$ are the polygons (`turns` in the code)
- $`K_i`$: points of an object (`of`)
- $`D = \{\text{width}, \text{length}\}`$: directions, with width as the first one

**Parameters**

- $`r_i`$: radius (`radius`)
- $`(a_{ik}, b_{ik})`$: point of an object before it is moved, seen from its middle (`own_x`, `own_y`)
- $`u_d`$: side of the plate (`plate`)
- $`A`$: area of all objects together

**Variables**

- $`s_d \in [0, u_d]`$: side of the rectangle (`side`)
- $`c_{id}`$: where the middle of an object is (`place`)
- $`\gamma_i, \sigma_i \in [-1, 1]`$: cosine and sine of the rotation, fixed to 1 and 0 for a circle (`cosine`, `sine`)
- $`p_{ikd}`$: where a point is (`at`)
- $`n_{ijd} \in [-1, 1]`$: direction across a line between two objects (`across`)
- $`t_{ij}`$: position of this line (`offset`)

**Model**

```math
\begin{aligned}
\min \quad & \prod_{d \in D} s_d - A \\
\text{s.t.} \quad & \gamma_i^2 + \sigma_i^2 = 1 && \forall i \in P \\
& p_{ik1} = c_{i1} + a_{ik} \gamma_i - b_{ik} \sigma_i && \forall i,\ k \in K_i \\
& p_{ik2} = c_{i2} + a_{ik} \sigma_i + b_{ik} \gamma_i && \forall i,\ k \in K_i \\
& r_i \le p_{ikd} \le s_d - r_i && \forall i,\ k \in K_i,\ d \\
& \sum_{d \in D} n_{ijd}^2 = 1 && \forall i < j \\
& \sum_{d \in D} n_{ijd} p_{ikd} + r_i \le t_{ij} && \forall i < j,\ k \in K_i \\
& \sum_{d \in D} n_{ijd} p_{jkd} - r_j \ge t_{ij} && \forall i < j,\ k \in K_j
\end{aligned}
```

The constraints say, in order:

1. The cosine and the sine belong to the same angle.
2. The points of an object are rotated and moved together (two constraints).
3. The objects are in the rectangle.
4. The direction across the line has length 1.
5. The first object is on one side of the line
6. and the second one on the other side, so they don't overlap.

Two convex objects without overlap always have such a line between them.

There are many local optima. The code solves the model from 500 starts with CONOPT and keeps the best solution. Some starts are random. The others take the best solution so far and move one or two of its objects to a random place.

## Run it

```bash
uv run python minlplib/polygons_in_rectangle/gamspy_model.py                             # kall_circlespolygons_c1p11
uv run python minlplib/polygons_in_rectangle/gamspy_model.py kall_circlesrectangles_c6r1
```

All instances fit the demo license.

There is no `instances.csv`, because an instance only has a few numbers. They are in [data_loader.py](data_loader.py).

## Results

CONOPT only finds local optima.

| Instance | Objects | Variables | Constraints | Waste | Reference value | Type |
|---|---|---|---|---|---|---|
| `kall_circlespolygons_c1p11` | 2 | 21 | 37 | 0.199602 | 0.199602 [1] | Published |
| `kall_circlespolygons_c1p12` | 2 | 21 | 37 | 0.339602 | 0.339602 [1] | Published |
| `kall_circlesrectangles_c1r13` | 2 | 21 | 37 | 0.214602 | 0.214602 [1] | Published |
| `kall_circlesrectangles_c6r1` | 7 | 101 | 142 | 7.164500 | 7.164500 [1] | Published |
| `kall_circlespolygons_c3p1b` | 4 | 48 | 88 | 3.613159 | 3.6296 [2] | Published |
| `kall_circlespolygons_c1p5b` | 6 | 131 | 361 | 3.767013 | 3.769606 [1] | Published |
| `kall_circlespolygons_c1p6a` | 7 | 165 | 471 | 3.521334 | 3.743965 [1] | Published |

For the last three instances, our rectangles are smaller than the published ones. We checked all solutions without the lines of the model, from the distance of each two objects. The tests do this for the best solutions of the instances with up to four objects, and for a worse solution of `kall_circlespolygons_c1p5b`, because its best one takes longer. MINLPLib's files of the last two instances have the same total area of the objects and the same largest rectangle.

`kall_circlespolygons_c3p1b` isn't in MINLPLib, and the paper doesn't list the corners of its polygon. We use the polygon of `kall_circlespolygons_c1p5b`: it has the right area, and the paper's value is a local optimum of our model. The paper reports a gap of almost 0 for its value, but our solution is better.

## Source

- **Problem and data:** the paper of Kallrath [2], tables 4 and 5 and the text below them, except for the polygon of `kall_circlespolygons_c3p1b` (see above). It is on the author's [website](https://josefkallrath.github.io/files/Kallrath2009.pdf), © Springer. Only the sizes of the objects and plates are used here.

References:

1. MINLPLib, instances [`kall_circlespolygons_c1p11`](https://www.minlplib.org/kall_circlespolygons_c1p11.html), [`kall_circlesrectangles_c6r1`](https://www.minlplib.org/kall_circlesrectangles_c6r1.html) and others.
2. J. Kallrath, "Cutting circles and polygons from area-minimizing rectangles", *Journal of Global Optimization* 43 (2009), 299–328.
