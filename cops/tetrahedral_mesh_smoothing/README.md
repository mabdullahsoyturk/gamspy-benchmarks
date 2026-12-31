# Tetrahedral mesh smoothing

Many simulations divide a body into tetrahedra, and they work best if the tetrahedra have a good shape, with six edges of about the same length. Improve a given mesh by moving its inner points. The points on the surface and the way in which the points are connected stay the same.

This is problem 19 of the COPS collection [1]. It is the version of [triangular mesh smoothing](../triangular_mesh_smoothing/README.md) with three dimensions.

## Formulation

**Sets**

- $`p, q, r \in P`$: points
- $`a \in \{1, 2, 3\}`$: axes (`x`, `y` and `z` in the code)
- $`t \in T`$: tetrahedra
- $`E_t`$: the six edges of tetrahedron $`t`$, as pairs of points (`edge` in the code)
- $`S_t`$: the four faces of tetrahedron $`t`$, as triples of points in counterclockwise order when seen from outside (`face` in the code)
- $`F \subseteq P`$: points that can't move (`fixed` in the code)

**Parameters**

- $`\bar{x}_{pa}`$: position of point $`p`$ in the given mesh (`data.position` in the code)
- $`v^{\min}`$: smallest volume that a tetrahedron can have (`data.min_volume` in the code). It is at most a tenth of the smallest volume in the given mesh. The exact rule is from COPSBenchmark.jl, because the report does not give one.

**Variables**

- $`x_{pa}`$: coordinate $`a`$ of point $`p`$ (`position` in the code)
- $`v_t \ge v^{\min}`$: volume of tetrahedron $`t`$ (`volume` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{t \in T} \frac{\sum_{(p, q) \in E_t} \sum_{a} (x_{pa} - x_{qa})^2}{12\, (3 v_t)^{2/3}} \\
\text{s.t.} \quad & 6 v_t = \sum_{(p, q, r) \in S_t} \sum_{a} x_{pa} \left( x_{q,a+1}\, x_{r,a+2} - x_{q,a+2}\, x_{r,a+1} \right) && \forall t \in T \\
& x_{pa} = \bar{x}_{pa} && \forall p \in F,\ a \in \{1, 2, 3\}
\end{aligned}
```

After axis 3 comes axis 1 again, so $`a + 1`$ and $`a + 2`$ are the two other axes.

**The objective** measures the shape of each tetrahedron by its six squared edges and its volume. A tetrahedron with equal edges of length $`l`$ has the volume $`l^3 / (6 \sqrt{2})`$, so its value is 1. Every other tetrahedron has a larger value, no matter what its size is. The report defines the same measure with matrices, as the *inverse weighted mean ratio*. The test checks that both give the same value.

**The constraint** computes the volume from the faces. Each face and the origin make a tetrahedron, and its volume counts as negative if the origin is on the outer side of the face. The lower limit on the volume also keeps the mesh from folding over itself.

In the report, the volume is not a variable, so its models have fewer variables. With the variable, the model is easier to read.

The model is nonlinear, and the solver looks for a local optimum. As in the report, it starts from the given mesh.

## Run it

```bash
uv run python cops/tetrahedral_mesh_smoothing/gamspy_model.py           # gear
uv run python cops/tetrahedral_mesh_smoothing/gamspy_model.py duct20
```

All meshes need a full license. The other instances are listed in [instances.csv](instances.csv) and are downloaded when you use them. The files have the same format as the triangular meshes.

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every mesh below.

| Mesh | Points | Tetrahedra | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `gear` | 866 | 3,116 | 5,714 | 3,116 | 4,151.64 | 4,151.63 [1] | Published |
| `duct20` | 1,067 | 4,104 | 7,305 | 4,104 | 4,826.85 | 4,826.85 [1] | Published |
| `hook` | 1,190 | 4,675 | 8,245 | 4,675 | 6,057.35 | 6,057.35 [1] | Published |
| `foam5` | 1,337 | 4,847 | 8,858 | 4,847 | 6,425.60 | 6,425.60 [1] | Published |
| `duct15` | 2,139 | 9,000 | 15,417 | 9,000 | 10,495.1 | 10,495.1 [1] | Published |
| `duct12` | 4,199 | 19,222 | 31,819 | 19,222 | 22,307.6 | | None |

For `gear`, our value is 4,151.636, so the report seems to cut off the last digit instead of rounding.

The mesh `duct12` comes with the others, but the report has no result for it, so there is no value to compare with.

The test also makes a small mesh, moves its inner points at random and checks that the model finds a local optimum.

## Source

- **Problem:** COPS 3.0 [1].
- **Meshes:** [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl), under the [MIT license](DATA_LICENSE).

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 19 and Table 19.2.
