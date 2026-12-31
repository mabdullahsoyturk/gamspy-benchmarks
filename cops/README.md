# COPS

[COPS](https://www.mcs.anl.gov/~more/cops/) is a collection of large nonlinear problems from Argonne National Laboratory [1]: shapes, paths of rockets and robots, estimation of chemical reactions, and problems on a grid. Each problem has a size that can grow, and the report gives values for several sizes.

This folder has GAMSPy models for 22 of its problems. Each one reads its instance data and checks its result against a reference value. Each problem has its own README with the formulation, the results and the sources.

## Data and license

COPS has no instance files: most problems need only a few numbers from the report. The measurements of the estimation problems, and the meshes of the smoothing and transition-state problems, are copied from [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl), which has the MIT license. Each smoothing problem keeps one mesh in its own `data` folder and downloads the others, and the transition-state problems share their meshes in [common/cops_meshes](../common/cops_meshes). Six of the problems with differential equations (catalyst mixing, flow in a channel and the four estimation problems) share the collocation code in [common/collocation.py](../common/collocation.py).

## Problems

The default run is the run without arguments, `uv run python cops/<problem>/gamspy_model.py`, which solves the default instance. This instance is in the repo. We checked it with GAMSPy 1.31.1 and its demo license, which allows 2,000 variables and 2,000 constraints for linear models and 1,000 for others. The default run fits this license for 17 of the 22 problems. The README of each problem says which instances need a full license.

### Geometry and shapes

| Problem | Model type |
|---|---|
| [Largest small polygon](largest_small_polygon/README.md) | NLP |
| [Electrons on a sphere](electrons_on_a_sphere/README.md) | NLP |
| [Optimal cam shape](optimal_cam_shape/README.md) | NLP |
| [Hanging chain](hanging_chain/README.md) | NLP |

### Parameter estimation

| Problem | Model type |
|---|---|
| [Isomerization of α-pinene](isomerization_of_alpha_pinene/README.md) | NLP |
| [Marine population dynamics](marine_population_dynamics/README.md) | NLP |
| [Catalytic cracking of gas oil](catalytic_cracking_of_gas_oil/README.md) | NLP |
| [Methanol to hydrocarbons](methanol_to_hydrocarbons/README.md) | NLP |

### Optimal control

| Problem | Model type |
|---|---|
| [Robot arm](robot_arm/README.md) | NLP |
| [Particle steering](particle_steering/README.md) | NLP |
| [Goddard rocket](goddard_rocket/README.md) | NLP |
| [Hang glider](hang_glider/README.md) | NLP |
| [Catalyst mixing](catalyst_mixing/README.md) | NLP |

### Boundary value problems

| Problem | Model type |
|---|---|
| [Flow in a channel](flow_in_a_channel/README.md) | CNS |
| [Elastic-plastic torsion](elastic_plastic_torsion/README.md) | QCP |
| [Journal bearing](journal_bearing/README.md) | QCP |
| [Minimal surface with obstacle](minimal_surface_with_obstacle/README.md) | NLP |

### Mesh smoothing

| Problem | Model type |
|---|---|
| [Triangular mesh smoothing](triangular_mesh_smoothing/README.md) | NLP |
| [Tetrahedral mesh smoothing](tetrahedral_mesh_smoothing/README.md) | NLP |

### Transition states

| Problem | Model type |
|---|---|
| [Lane-Emden transition states](lane_emden_transition_states/README.md) | NLP |
| [Dirichlet transition states](dirichlet_transition_states/README.md) | NLP |
| [Henon transition states](henon_transition_states/README.md) | NLP |

## References

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004).
