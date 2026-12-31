# Henon transition states

Two valleys are separated by a ridge. Find the path from one valley to the other whose highest point is as low as possible. This highest point is a mountain pass, also called a transition state. As in the [Lane-Emden problem](../lane_emden_transition_states/README.md), a place in the landscape is a function, and its height is the energy of the function.

This is problem 22 of the COPS collection [1].

## Continuous problem

The area $`D`$ is a circle with radius 1. A square with sides of length 1 is cut out of its center. The functions $`u(x, y)`$ are 0 on the boundary of the circle and of the square. The energy of a function is

```math
f(u) = \int_D \frac12 \lVert \nabla u \rVert^2 - \frac{\lVert s \rVert}{4} u^4
```

where $`\lVert s \rVert`$ is the distance of the place $`s = (x, y)`$ from the center of the circle.

## Formulation

The model is the same as for the [Lane-Emden problem](../lane_emden_transition_states/README.md#formulation), which explains it. Only the area and one of the parameters are different:

- $`w_i`$: a third of the area of all triangles around node $`i`$, multiplied by its distance from the center

From a straight path, the solver gets worse results. So it starts from a path that goes over the mountain pass, which [common/transition_states.py](../../common/transition_states.py) computes directly.

## Run it

```bash
uv run python cops/henon_transition_states/gamspy_model.py      # 20 points
uv run python cops/henon_transition_states/gamspy_model.py 40
```

Both need a full license.

The number of points is the only choice, so there is no `instances.csv` here. The mesh is in [common/cops_meshes](../../common/cops_meshes).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below. The mesh has 270 nodes inside the area.

| Points | Variables | Constraints | Highest energy | Reference value | Type |
|---|---|---|---|---|---|
| 10 | 3,241 | 21 | 0.0848141 | 4.26810 [1] | Published |
| 20 | 5,941 | 41 | 75.2141 | 75.2141 [1] | Published |
| 40 | 11,341 | 81 | 117.906 | 125.971 [1] | Published |

The variables include the values at the two ends of the path, which are fixed. The reference values are the lowest ones in the report, where the solvers often found different values.

For 10 and 40 points, our values are lower than all values in the report. This doesn't mean that the report has a wrong mountain pass. A path with few points can step over the ridge, and our paths do this at a better place. A lower value is further away from the mountain pass, so it is not more useful. The energy of the mountain pass itself, computed directly on this mesh, is 132.531. The results get closer to it with more points and stay below it, as expected.

## Source

- **Problem:** COPS 3.0 [1].
- **Mesh:** copied from [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl), under the [MIT license](../../common/cops_meshes/DATA_LICENSE).

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 22 and Table 22.2.
