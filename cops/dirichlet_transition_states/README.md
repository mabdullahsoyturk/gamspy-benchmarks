# Dirichlet transition states

Two valleys are separated by a ridge. Find the path from one valley to the other whose highest point is as low as possible. This highest point is a mountain pass, also called a transition state. As in the [Lane-Emden problem](../lane_emden_transition_states/README.md), a place in the landscape is a function, and its height is the energy of the function.

This is problem 21 of the COPS collection [1].

## Continuous problem

The functions $`u(x, y)`$ are defined on the circle $`D`$ with radius 1 and are 0 on its boundary. The energy of a function is

```math
f(u) = \int_D \frac{\varepsilon^2}{2} \lVert \nabla u \rVert^2 + \frac12 u^2 - \frac14 u^4
```

with $`\varepsilon = 0.1`$. Because $`\varepsilon`$ is small, steep functions cost little energy, and the function at the mountain pass is a narrow peak.

## Formulation

The model is the same as for the [Lane-Emden problem](../lane_emden_transition_states/README.md#formulation), which explains it. Only the energy of a function is different, and with it two of the parameters:

- $`K_{ij}`$: energy from the values at nodes $`i`$ and $`j`$. It now contains $`\varepsilon^2`$, and for $`i = j`$ also a third of the area of the triangles around the node, for the term $`\frac12 u^2`$.
- $`w_i`$: a third of the area of all triangles around node $`i`$, as before

The solver starts from points at equal distances on the straight path.

## Run it

```bash
uv run python cops/dirichlet_transition_states/gamspy_model.py      # 20 points
uv run python cops/dirichlet_transition_states/gamspy_model.py 10
```

Both need a full license.

The number of points is the only choice, so there is no `instances.csv` here. The mesh is in [common/cops_meshes](../../common/cops_meshes).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below. The mesh has 449 nodes inside the circle.

| Points | Variables | Constraints | Highest energy | Reference value | Type |
|---|---|---|---|---|---|
| 10 | 5,389 | 21 | 0.000933495 | 0.000933495 [1] | Published |
| 20 | 9,879 | 41 | 0.0171465 | 0.0171464 [1] | Published |
| 40 | 18,859 | 81 | 0.0301528 | 0.0301527 [1] | Published |

The variables include the values at the two ends of the path, which are fixed.

These are local optima, and there are lower ones for few points, because such a path can step over the ridge at a better place. For 10 points, two solvers in the report found paths with much lower energies, $`1.9 \cdot 10^{-6}`$ and $`2.8 \cdot 10^{-12}`$, while two others found the value above. For 20 points, we found 0.00878 from another starting path, which goes across the mountain pass. A lower value isn't more useful here, because it is further away from the mountain pass.

[common/transition_states.py](../../common/transition_states.py) also computes the mountain pass directly, without a path. Its energy on this mesh is 0.030212. The results get closer to it with more points and stay below it, as expected.

## Source

- **Problem:** COPS 3.0 [1].
- **Mesh:** copied from [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl), under the [MIT license](../../common/cops_meshes/DATA_LICENSE).

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 21 and Table 21.2.
