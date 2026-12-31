# MIPLIB 2017

[MIPLIB 2017](https://miplib.zib.de/) is a library of 1,065 mixed-integer linear instances, with the best known value of each, where one is known [1]. Its files are flat: they list each variable and constraint, without the sets and tables of the model. So the models here are built from the source of each problem instead. Only problems whose source data is public are here; see [the findings](../docs/research/miplib.md).

This folder has GAMSPy models for 49 of its problems. Each one reads its instance data and checks its result against a reference value. Each problem has its own README with the formulation, the results and the sources.

## Data and license

The license of the data depends on the source. For example, the MiniZinc benchmarks have the MIT license, and the SLIM data has the BSD-3-Clause license. Some problems need no data, and many sources state no license, or don't say which one. Each README names the source, and its license if one is stated.

## Problems

Where a problem has two model types, it uses both: for example a relaxation and the full model, a second model for some instances, or one only in the tests. Its README explains how. The default run is the run without arguments, `uv run python miplib/<problem>/gamspy_model.py`, which solves the default instance. For most problems, this instance is in the repo, but 9 problems download it when it is first used: protein design, minimum number of toll booths, lot sizing with product families, bin packing with contiguity, capacitated network design with link modules, maritime inventory routing, curriculum-based course timetabling, high school timetabling and nurse rostering. We checked it with GAMSPy 1.31.1 and its demo license, which allows 2,000 variables and 2,000 constraints for linear models and 1,000 for others. The default run fits this license for 39 of the 49 problems. The README of each problem says which instances need a full license.

### Puzzles and recreational mathematics

| Problem | Model type |
|---|---|
| [EnLight puzzle](enlight_puzzle/README.md) | MIP |
| [Squaring the square](squaring_the_square/README.md) | MIP |
| [Queens that attack at most one other queen](queens_one_attack/README.md) | MIP |
| [Two copies of each letter at a fixed distance](letters_at_fixed_distance/README.md) | MIP |
| [Two-coloring of Pythagorean triples](pythagorean_triples/README.md) | MIP |
| [Peg solitaire](peg_solitaire/README.md) | MIP |
| [Packing cubes into the smallest box](cubes_in_smallest_box/README.md) | MIP |
| [Golomb ruler](golomb_ruler/README.md) | MIP |
| [Fillomino puzzle](fillomino/README.md) | MIP |
| [Numberlink puzzle](numberlink/README.md) | MIP |

### Graphs and combinatorics

| Problem | Model type |
|---|---|
| [Fast matrix multiplication](fast_matrix_multiplication/README.md) | MIP |
| [Maximum independent set in code graphs](independent_set/README.md) | MIP |
| [Treewidth of a graph](treewidth/README.md) | MIP |
| [Pathwidth of a graph](pathwidth/README.md) | MIP |
| [Genus of a graph](graph_genus/README.md) | MIP |
| [Diameter-constrained minimum spanning tree](diameter_constrained_tree/README.md) | MIP |
| [Assigning people to balanced groups](balanced_groups/README.md) | MIP |
| [Free pizza vouchers](free_pizza/README.md) | MIP |

### Scheduling and timetabling

| Problem | Model type |
|---|---|
| [Watch schedule for a sailing crew](sailing_watch_schedule/README.md) | MIP |
| [Cumulative scheduling](cumulative_scheduling/README.md) | MIP |
| [Flexible job shop scheduling](flexible_job_shop/README.md) | MIP |
| [Multi-skilled project scheduling](multi_skilled_project/README.md) | MIP |
| [Group, facility and day scheduling](group_facility_day_scheduling/README.md) | MIP |
| [Train rescheduling after a delay](train_rescheduling/README.md) | MIP |
| [Ship scheduling with tides and tugs](ship_scheduling/README.md) | MIP |
| [Handball league schedule](handball_league/README.md) | MIP |
| [Basketball season schedule](basketball_season/README.md) | MIP |
| [Timetable of a small college](college_timetable/README.md) | MIP |
| [Curriculum-based course timetabling](curriculum_timetabling/README.md) | MIP |
| [High school timetabling](school_timetabling/README.md) | MIP |
| [Nurse rostering](nurse_rostering/README.md) | MIP |

### Routing, logistics and networks

| Problem | Model type |
|---|---|
| [Collecting the most gold within a fuel limit](gold_collection/README.md) | MIP |
| [Minimum number of toll booths](toll_booths/README.md) | MIP |
| [Strengthening roads before an earthquake](road_strengthening/README.md) | MIP |
| [Capacitated network design with link modules](network_design/README.md) | MIP |
| [Pipe routing in a plant](pipe_routing/README.md) | MIP |
| [Maritime inventory routing](maritime_inventory_routing/README.md) | MIP |

### Planning, packing and configuration

| Problem | Model type |
|---|---|
| [Cash management for cash machines](cash_management/README.md) | MIP, RMIP |
| [Lot sizing with product families](family_lot_sizing/README.md) | MIP |
| [Bin packing with contiguity](contiguous_bin_packing/README.md) | MIP |
| [Packing rectangles into the smallest square](square_packing/README.md) | MIP |
| [Rack configuration](rack_configuration/README.md) | MIP |

### Data, computing and science

| Problem | Model type |
|---|---|
| [Data-driven scoring systems](scoring_systems/README.md) | MIP |
| [Pattern set mining](pattern_set_mining/README.md) | MIP |
| [Linear-to-program synthesis](linear_to_program/README.md) | MIP |
| [Decomposition of a radiation therapy matrix](radiation_therapy/README.md) | MIP |
| [Differential attack on AES](aes_differential_attack/README.md) | MIP |
| [Protein design](protein_design/README.md) | MIP |
| [Optimal control of opinions](opinion_control/README.md) | MIP |

## References

1. A. Gleixner, G. Hendel, G. Gamrath and others, ["MIPLIB 2017: data-driven compilation of the 6th mixed-integer programming library"](https://doi.org/10.1007/s12532-020-00194-3), *Mathematical Programming Computation* 13 (2021), 443–490.
