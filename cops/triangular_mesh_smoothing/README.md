# Triangular mesh smoothing

Many simulations divide an area into triangles, and they work best if the triangles have a good shape, with three sides of about the same length. Improve a given mesh by moving its inner points. The points on the boundary and the way in which the points are connected stay the same.

This is problem 18 of the COPS collection [1].

## Formulation

**Sets**

- $`p, q \in P`$: points
- $`t \in T`$: triangles
- $`S_t`$: the three sides of triangle $`t`$, as pairs of points $`(p, q)`$ in counterclockwise order (`side` in the code)
- $`F \subseteq P`$: points that can't move (`fixed` in the code)

**Parameters**

- $`(\bar{x}_p, \bar{y}_p)`$: position of point $`p`$ in the given mesh (`data.position` in the code)
- $`a^{\min}`$: smallest area that a triangle can have (`data.min_area` in the code). It is at most a tenth of the smallest area in the given mesh. The exact rule is from COPSBenchmark.jl, because the report does not give one.

**Variables**

- $`(x_p, y_p)`$: position of point $`p`$ (`position` in the code)
- $`a_t \ge a^{\min}`$: area of triangle $`t`$ (`area` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{t \in T} \frac{\sum_{(p, q) \in S_t} \left( (x_p - x_q)^2 + (y_p - y_q)^2 \right)}{4 \sqrt{3}\, a_t} \\
\text{s.t.} \quad & 2 a_t = \sum_{(p, q) \in S_t} \left( x_p y_q - x_q y_p \right) && \forall t \in T \\
& x_p = \bar{x}_p, \quad y_p = \bar{y}_p && \forall p \in F
\end{aligned}
```

**The objective** measures the shape of each triangle by its three squared sides and its area. A triangle with equal sides of length $`l`$ has the area $`\sqrt{3}\, l^2 / 4`$, so its value is 1. Every other triangle has a larger value, no matter what its size is. The report defines the same measure with matrices, as the *inverse weighted mean ratio*. The test checks that both give the same value.

**The constraint** is the shoelace formula for the area. The area of a triangle that is turned over would be negative, so the lower limit also keeps the mesh from folding over itself.

In the report, the area is not a variable, so its models have fewer variables. With the variable, the model is easier to read.

The model is nonlinear, and the solver looks for a local optimum. As in the report, it starts from the given mesh.

## Run it

```bash
uv run python cops/triangular_mesh_smoothing/gamspy_model.py         # pacman
uv run python cops/triangular_mesh_smoothing/gamspy_model.py deer
```

All three meshes need a full license. The other instances are listed in [instances.csv](instances.csv) and are downloaded when you use them. The comments in [data_loader.py](data_loader.py) explain the file format.

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every mesh below.

| Mesh | Points | Triangles | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `pacman` | 682 | 1,182 | 2,546 | 1,182 | 1,250.45 | 1,250.45 [1] | Published |
| `deer` | 1,122 | 1,896 | 4,140 | 1,896 | 2,011.74 | 2,011.74 [1] | Published |
| `turtle` | 2,222 | 4,025 | 8,469 | 4,025 | 4,215.23 | 4,215.23 [1] | Published |

The file of `pacman` has one more point, which is not part of any triangle. The data loader leaves it out.

The test also makes a perfect mesh of triangles with equal sides and moves its inner points at random. The model moves them back to where they were.

## Source

- **Problem:** COPS 3.0 [1].
- **Meshes:** [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl), under the [MIT license](DATA_LICENSE).

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 18 and Table 18.2.
