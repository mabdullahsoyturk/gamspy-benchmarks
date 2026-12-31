# Circle packing for a planar graph

A graph is planar if it can be drawn without crossing edges. For each such graph, there are circles that touch exactly when their nodes are neighbors, and that never overlap. This is the theorem of Koebe, Andreev and Thurston. Find these circles for a graph with 20 nodes, where the centers of the three outer circles are given.

This is the problem of the instance `tricp` of MINLPLib [1]. The source names a paper by Fünfzig, Michelucci and Foufou [2].

## Formulation

**Sets**

- $`i, j \in I`$: nodes, where $`C \subset I`$ are the three outer ones (`corners` in the code)
- $`E`$: edges between neighbors, with $`i < j`$ (`edges`)
- $`k \in K`$: the two coordinates

**Parameters**

- $`c_{ik}`$: position of an outer node (`corner_position`)

**Variables**

- $`x_{ik}`$: center of the circle (`x`)
- $`r_i \ge 0.001`$: radius (`r`)
- $`a_{ij} \ge 0`$: how much two neighbors are too far apart (`apart`)
- $`o_{ij} \ge 0`$: how much two neighbors overlap (`overlap`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i, j) \in E} \left( a_{ij} + o_{ij} \right) \\
\text{s.t.} \quad & \sum_{k \in K} \left( x_{ik} - x_{jk} \right)^2 = (r_i + r_j)^2 + a_{ij} - o_{ij} && \forall (i, j) \in E \\
& \sum_{k \in K} \left( x_{ik} - x_{jk} \right)^2 \ge (r_i + r_j)^2 && \forall (i, j) \notin E, i < j \\
& x_{ik} = c_{ik} && \forall i \in C, k \in K
\end{aligned}
```

Two circles touch if the distance of their centers is the sum of their radii. The first constraint says this for neighbors, and the variables $`a`$ and $`o`$ measure the error. The second one keeps all other circles apart. The best value is 0, and then the circles are what we look for.

The source also allows an error in the second constraint, keeps all coordinates between 0 and 20, and multiplies all lengths by 100. Our model doesn't need any of this.

**A good start**

The constraints are nonconvex, and a solver can end with circles that don't fit together. The code therefore draws the graph first. In a method by Tutte, each inner node lies in the middle of its neighbors, which gives a drawing without crossing edges. This only needs a system of linear equations. The first guess for a radius is half of the distance to the nearest neighbor. A solver can still get stuck, so the code tries again from slightly shifted drawings until the error is 0.

## Run it

```bash
uv run python minlplib/planar_graph_circle_packing/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found the circles.

| Instance | Variables | Constraints | Total error | Reference value | Type |
|---|---|---|---|---|---|
| `tricp` | 168 | 190 | 0 | 0 [1] | Published |

An error can't be below 0, so the solution is optimal. From 40 random starts, the solver only found the circles 11 times. From 60 slightly shifted drawings, it found them 45 times.

The value 0 says little about the circles, so the test also checks each pair of them. It then computes the radii in a different way, with Thurston's method. That method only uses the angles between the neighbors of a circle, which have to add up to a full circle. It gives the same radii.

The three outer circles have radii of 5, 5 and 6.18, and the smallest inner one has a radius of 0.0066.

## Source

- **Problem:** the description and the equations in the GAMS Model Library. We had no access to the paper [2].
- **Data:** the model [`tricp`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_tricp.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the graph and the positions are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`tricp`](https://www.minlplib.org/tricp.html).
2. C. Fünfzig, D. Michelucci and S. Foufou, "Nonlinear systems solver in floating-point arithmetic using LP reduction", *SIAM/ACM Joint Conference on Geometric and Physical Modeling* (2009).
