# Lane-Emden transition states

Two valleys are separated by a ridge. Find the path from one valley to the other whose highest point is as low as possible. This highest point is a mountain pass, also called a transition state. Here, a place in the landscape is not a point on a map but a whole function, and its height is the energy of the function.

This is problem 20 of the COPS collection [1]. The [Dirichlet](../dirichlet_transition_states/README.md) and [Henon](../henon_transition_states/README.md) problems look for a mountain pass of other energies, with the same model.

## Continuous problem

The functions $`u(x, y)`$ are defined on the square $`D = [-1, 1] \times [-1, 1]`$ and are 0 on its boundary. The report calls it the unit square, but its mesh and figure use this larger one. The energy of a function is

```math
f(u) = \int_D \frac12 \lVert \nabla u \rVert^2 - \frac14 u^4
```

It is 0 for $`u = 0`$, the bottom of the first valley. In every direction from there, it first rises and then falls below 0. A mountain pass is a solution of the Lane-Emden equation $`-\Delta u = u^3`$.

## Formulation

The path is described by $`m`$ points between its two ends. Each point is a function. A mesh divides the square into triangles, and the function is linear in each triangle, so it is given by its values at the nodes of the mesh. The energy is then a sum over the nodes.

**Sets**

- $`k \in \{0, \dots, m + 1\}`$: points of the path, including its two ends
- $`i, j \in I`$: nodes of the mesh inside the square. The value at nodes on the boundary is 0.

**Parameters**

- $`K_{ij}`$: energy from the values at nodes $`i`$ and $`j`$ (`stiffness` in the code). It is only different from 0 if $`i = j`$ or if a side of a triangle connects them.
- $`w_i`$: a third of the area of all triangles around node $`i`$ (`weight` in the code)
- $`e_i`$: value at node $`i`$ at the end of the path
- $`h = \frac{2}{m + 1} \lVert e \rVert`$: largest distance between two neighbors on the path (`max_step` in the code). The path can be up to twice as long as the straight one. The report does not say how it chooses $`h`$, so this rule is from COPSBenchmark.jl.

The path ends at a multiple of a function that comes with the mesh. It is the multiple for which the energy has fallen to 0 again.

**Variables**

- $`u_{ki}`$: value at node $`i`$ of the function at point $`k`$ of the path (`value` in the code)
- $`z`$: highest energy on the path (`height` in the code)

**Model**

```math
\begin{aligned}
\min \quad & z \\
\text{s.t.} \quad & \frac12 \sum_{i \in I} \sum_{j \in I} K_{ij} u_{ki} u_{kj} - \frac14 \sum_{i \in I} w_i u_{ki}^4 \le z && \forall k \in \{1, \dots, m\} \\
& \sum_{i \in I} (u_{k+1,i} - u_{ki})^2 \le h^2 && \forall k \in \{0, \dots, m\} \\
& u_{0i} = 0, \quad u_{m+1,i} = e_i && \forall i \in I
\end{aligned}
```

The model is nonlinear and not convex, so the solver looks for a local optimum. It starts from points at equal distances on the straight path.

Only the points of the path count, not the way between them. A path with few points can step over the ridge, so its highest point can be lower than the mountain pass. With more points, it gets closer to the mountain pass.

## Run it

```bash
uv run python cops/lane_emden_transition_states/gamspy_model.py      # 20 points
uv run python cops/lane_emden_transition_states/gamspy_model.py 10
```

Both need a full license. The test also solves the problem on a small mesh that fits the demo license.

The number of points is the only choice, so there is no `instances.csv` here. The mesh is in [common/cops_meshes](../../common/cops_meshes).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below. The mesh has 481 nodes inside the square.

| Points | Variables | Constraints | Highest energy | Reference value | Type |
|---|---|---|---|---|---|
| 10 | 5,773 | 21 | 8.49464 | 8.49464 [1] | Published |
| 20 | 10,583 | 41 | 9.11000 | 9.11000 [1] | Published |
| 40 | 20,203 | 81 | 9.28490 | 9.28489 [1] | Published |

The variables include the values at the two ends of the path, which are fixed.

[common/transition_states.py](../../common/transition_states.py) also computes the mountain pass directly, without a path. Its energy on this mesh is 9.34744. The results get closer to it with more points and stay below it, as expected.

## Source

- **Problem:** COPS 3.0 [1]. The idea of finding a mountain pass with such a path is from Moré and Munson [2].
- **Mesh:** copied from [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl), under the [MIT license](../../common/cops_meshes/DATA_LICENSE).

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 20 and Table 20.2.
2. J. J. Moré and T. S. Munson, "Computing mountain passes", Argonne National Laboratory, Preprint ANL/MCS-P957-0502 (2002).
