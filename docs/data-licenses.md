# Data without a stated license

This list is for the maintainer who approves the release. It names every problem whose committed data comes from a source that states no license, with a suggested fix. It isn't legal advice. It was made on 31 December 2026 from the README of each problem and the websites of the sources.

There are 73 such problems in the tables of sections 1 and 3, plus 13 of COPS in section 4. Section 2 lists 21 others that are already fixed. All other problems have a license that allows sharing, or commit no data of others.

## Before you start

- **Deleting a file doesn't remove it from the git history.** If data has to go, publish the repo without its old history.
- **Pipelines never download.** If a committed instance is deleted, its test needs the mark `download`, and a pipeline then skips it. So a problem should keep a small instance of our own that a pipeline can test.
- **An own instance needs a new reference value.** Use a proven or computed one, as [PLAN.md](../PLAN.md) describes.
- **Small sets of numbers** may not be protected by copyright, but this depends on the country, and the EU also protects databases. Whoever approves the release should decide where "keep" is fine.

## 1. GAMS Model Library

**Suggested fix for all 40:** ask GAMS once for permission to publish these numbers under the MIT license. Then add one sentence about it to the README of MINLPLib, and replace "Its page states no license for the data" in the problems. The library is © GAMS Development Corporation. The [license agreement](https://www.gams.com/GAMS_EULA.pdf) of GAMS says that the terms of the model libraries are in or with the libraries, and gives no assurance that they are free of the rights of others. Some models were contributed or are from books, so ask about this too.

| Problem | Model | Data |
|---|---|---|
| [Agricultural sector model](../minlplib/agricultural_sector_model/README.md) | [`demo7`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_demo7.html) | all |
| [Multiproduct batch plant design](../minlplib/batch_plant_design/README.md) | [`batchdes`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_batchdes.html) | all |
| [Maximum likelihood of blood pressure groups](../minlplib/blood_pressure_groups/README.md) | [`like`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_like.html) | all |
| [Bulkhead design of an oil tanker](../minlplib/bulkhead_design/README.md) | [`ship`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_ship.html) | all |
| [General equilibrium model of Cameroon](../minlplib/cameroon_equilibrium/README.md) | [`camcns`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_camcns.html) | all |
| [Chemical equilibrium of a gas mixture](../minlplib/chemical_equilibrium/README.md) | [`chem`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_chem.html) | all |
| [Coil spring design](../minlplib/coil_spring_design/README.md) | [`spring`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_spring.html) | all |
| [Cycle stock with few replenishments](../minlplib/cycle_stock/README.md) | [`stockcc`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_stockcc.html) | all |
| [Economic load dispatch](../minlplib/economic_load_dispatch/README.md) | [`dispatch`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_dispatch.html) | all |
| [Chance-constrained feed mix](../minlplib/feed_mix/README.md) | [`chance`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_chance.html) | all |
| [Feed tray location in a distillation column](../minlplib/feed_tray_location/README.md) | [`feedtray`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_feedtray.html) | all |
| [Fuel scheduling and unit commitment](../minlplib/fuel_scheduling/README.md) | [`fuel`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_fuel.html) | all |
| [Cyclic scheduling of furnaces with decaying performance](../minlplib/furnace_scheduling/README.md) | [`csched`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_csched.html) | all |
| [Gas pipeline design with compressors](../minlplib/gas_pipeline_design/README.md) | [`gasnet`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_gasnet.html) | all |
| [Gas transmission in Belgium](../minlplib/gas_transmission_in_belgium/README.md) | [`gastrans`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_gastrans.html) | all |
| [Gear train design](../minlplib/gear_train_design/README.md) | [`gear`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_gear.html) | all |
| [Graph partitioning](../minlplib/graph_partitioning/README.md) | [`nemhaus`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_nemhaus.html) | `nemhaus` only |
| [Heat exchanger network synthesis](../minlplib/heat_exchanger_network/README.md) | [`synheat`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_synheat.html) | all |
| [Household consumption and work](../minlplib/household_consumption/README.md) | [`hhfair`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_hhfair.html) | all |
| [Hydrothermal scheduling](../minlplib/hydrothermal_scheduling/README.md) | [`hydro`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_hydro.html) | all |
| [General equilibrium model of India](../minlplib/india_equilibrium/README.md) | [`gancns`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_gancns.html) | all |
| [Machine selection in just-in-time flow shops](../minlplib/just_in_time_flow_shop/README.md) | [`jit`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_jit.html) | all |
| [General equilibrium model of Korea](../minlplib/korea_equilibrium/README.md) | [`korcns`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_korcns.html) | all |
| [Launch vehicle design](../minlplib/launch_vehicle_design/README.md) | [`launch`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_launch.html) | all |
| [Market equilibrium with activity analysis](../minlplib/market_equilibrium/README.md) | [`prolog`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_prolog.html) | all |
| [Nonsharp distillation sequences](../minlplib/nonsharp_distillation/README.md) | [`nsharpx`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_nsharpx.html) | all |
| [Oil trade and production of OPEC](../minlplib/opec_oil_trade/README.md) | [`otpop`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_otpop.html) | all |
| [Optimal economic growth](../minlplib/optimal_economic_growth/README.md) | [`chakra`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_chakra.html), [`ramsey`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_ramsey.html) | all |
| [Worst case of an option portfolio](../minlplib/option_portfolio/README.md) | [`worst`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_worst.html) | all |
| [Circle packing for a planar graph](../minlplib/planar_graph_circle_packing/README.md) | [`tricp`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_tricp.html) | all |
| [Pooling](../minlplib/pooling/README.md) | [`pool`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_pool.html) | all |
| [Pump configuration](../minlplib/pump_configuration/README.md) | [`pump`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_pump.html) | all |
| [Reactor choice for a product portfolio](../minlplib/reactor_choice/README.md) | [`kport`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_kport.html) | all |
| [Social accounting matrix balancing](../minlplib/social_accounting_matrix/README.md) | [`cesam2`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_cesam2.html) | all |
| [Substitution and structural change](../minlplib/structural_change/README.md) | [`chenery`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_chenery.html) | all |
| [Tank size design](../minlplib/tank_size_design/README.md) | [`tanksize`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_tanksize.html) | all |
| [Hydrodealkylation of toluene](../minlplib/toluene_hydrodealkylation/README.md) | [`hda`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_hda.html) | all |
| [Energy and economy of the USA](../minlplib/usa_energy_economy/README.md) | [`etamac`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_etamac.html) | all |
| [Water distribution network design](../minlplib/water_network_design/README.md) | [`water`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_water.html) | `water` only |
| [Winding factor of electrical machines](../minlplib/winding_factor/README.md) | [`windfac`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_windfac.html) | all |

## 2. Unchanged files of others

Done: 21 problems used copied files from sources that state no license, or from a repository with the GPL v3. These files are deleted. Each problem now has a small default instance that we made up, called `example` (`example-congested` for optimal transmission switching). The code downloads the originals when they are first used. The old files are still in the git history on GitLab.

[Period traveling salesman](../or_library/period_traveling_salesman/README.md), [Period vehicle routing](../or_library/period_vehicle_routing/README.md), [Cross-dock door assignment](../minlplib/cross_dock_door_assignment/README.md), [Generalized quadratic assignment](../minlplib/generalized_quadratic_assignment/README.md), [Radio link frequency assignment](../minlplib/radio_link_frequency_assignment/README.md), [Recursive circle packing](../minlplib/recursive_circle_packing/README.md), [Lot sizing](../or_library/lot_sizing/README.md), [Edge-weighted k-cardinality tree](../or_library/edge_weighted_k_cardinality_tree/README.md), [Nonlinear network design](../minlplib/nonlinear_network_design/README.md), [Sensor placement](../minlplib/sensor_placement/README.md), [Cumulative scheduling](../miplib/cumulative_scheduling/README.md), [AC optimal power flow](../minlplib/ac_optimal_power_flow/README.md), [Optimal transmission switching](../minlplib/optimal_transmission_switching/README.md), [Single-mode RCPSP](../psplib/single_mode_rcpsp/README.md), [Multi-mode RCPSP](../psplib/multi_mode_rcpsp/README.md), [Resource investment](../psplib/resource_investment/README.md), [Symmetric TSP](../tsplib/symmetric_tsp/README.md), [Asymmetric TSP](../tsplib/asymmetric_tsp/README.md), [Hamiltonian cycle](../tsplib/hamiltonian_cycle/README.md), [Sequential ordering](../tsplib/sequential_ordering/README.md), [Capacitated vehicle routing](../tsplib/capacitated_vehicle_routing/README.md).

## 3. Numbers taken from a source

These are in our own tables or in `data_loader.py`, and nothing else of the source is copied. [MINLPLib](https://www.minlplib.org/) has the license CC BY 4.0. Where it has the same instance, the numbers can be credited to it, if they can be found in its file. Its files are flat, so not every table can be read from them. The license also only helps if MINLPLib was allowed to give it.

| Problem | Committed data | Suggested fix |
|---|---|---|
| [Bipartite crossing minimization](../minlplib/crossing_minimization/README.md) | Edges, from POLIP | MINLPLib has `edgecross10-010` and `edgecross20-040`. Compare the numbers and credit MINLPLib. |
| [Graph partitioning](../minlplib/graph_partitioning/README.md) | Edges and weights, from POLIP. `nemhaus` is in the table of the GAMS Model Library. | MINLPLib has `graphpart_2g-0044-1601`. Compare the numbers and credit MINLPLib. Check if it has the other graphs too. |
| [Maximum cut](../minlplib/maximum_cut/README.md) | Edges and weights, from the Biq Mac library | Ask A. Wiegele, who has the library. MINLPLib's `toroidal` instances came through QPLIB with other coefficients, so they don't help. |
| [Single-row facility layout](../minlplib/single_row_layout/README.md) | Lengths and weights, from POLIP | MINLPLib has `faclay20h`, `faclay25` and `faclay30`. Compare the numbers and credit MINLPLib. |
| [Tournament breaks](../minlplib/tournament_breaks/README.md) | Schedules, from POLIP | MINLPLib has `sporttournament06` to `sporttournament16`. Compare the numbers and credit MINLPLib. The schedules may have to be worked out from the coefficients. |
| [Low autocorrelated binary sequences](../minlplib/autocorrelated_sequences/README.md) | Two numbers for each instance, from POLIP | Keep. Two sizes are hardly data. |
| [Multi-commodity facility location](../minlplib/multi_commodity_facility_location/README.md) | Costs and demands, from the MINOPT Model Library | MINLPLib has `fac1` to `fac3`, which are the same problems. Compare the numbers and credit MINLPLib. |
| [Nuclear reactor reload pattern](../minlplib/nuclear_reactor_reload/README.md) | Tables, from MacMINLP | MINLPLib has `nuclearva` and `nuclear25`. Compare the numbers and credit MINLPLib. |
| [Product positioning](../minlplib/product_positioning/README.md) | Customers and products, from MacMINLP | MINLPLib has `ex4`. Compare the numbers and credit MINLPLib. |
| [Space truss design](../minlplib/space_truss_design/README.md) | Bars, from MacMINLP | MINLPLib has `space25` and `space25a`. Compare the numbers and credit MINLPLib. |
| [Trim loss minimization](../minlplib/trim_loss_minimization/README.md) | Numbers, from MacMINLP | MINLPLib has `tln2` to `tln12`. Compare the numbers and credit MINLPLib. |
| [Safety layout](../minlplib/safety_layout/README.md) | Units and connections, from the CMU-IBM project | MINLPLib has `slay04m` to `slay10m`. Compare the numbers and credit MINLPLib. |
| [Parameter estimation with errors in all variables](../minlplib/parameter_estimation/README.md) | Measurements, from the Floudas handbook | MINLPLib has `ex8_4_1` and `ex8_4_3`. Compare the numbers and credit MINLPLib. |
| [Homogeneous azeotropes](../minlplib/homogeneous_azeotropes/README.md) | Constants, from the Floudas handbook | MINLPLib has `ex14_2_1`. Compare the numbers and credit MINLPLib. |
| [Phase equilibrium](../minlplib/phase_equilibrium/README.md) | Constants, from the Floudas handbook | MINLPLib has `ex6_1_1` and `ex6_1_3`. Compare the numbers and credit MINLPLib. |
| [Phase stability](../minlplib/phase_stability/README.md) | Constants, from the Floudas handbook | MINLPLib has `ex6_1_2` and `ex6_1_4`. Compare the numbers and credit MINLPLib. |
| [Reactor network synthesis](../minlplib/reactor_network_synthesis/README.md) | Constants, from the Floudas handbook | MINLPLib has `ex8_3_2`, `ex8_3_9` and `ex8_3_13`. Compare the numbers and credit MINLPLib. |
| [Batch plant design with uncertain demand](../minlplib/uncertain_batch_plant_design/README.md) | Constants, from the Floudas handbook | MINLPLib has `ex8_2_1b` and `ex8_2_4b`. Compare the numbers and credit MINLPLib. |
| [Molecular clusters](../minlplib/molecular_clusters/README.md) | Energy functions and limits, from the Floudas handbook | Keep. There is no table of data. |
| [Parabolic boundary control](../minlplib/parabolic_boundary_control/README.md) | A few constants, from H. D. Mittelmann's collection | Keep, or ask H. D. Mittelmann. MINLPLib's `parabol` instances came through QPLIB with other coefficients. |
| [Truck and trailer backing up](../minlplib/truck_and_trailer_backing_up/README.md) | A few constants, from D. Kraft | MINLPLib has `truck`. Compare the numbers and credit MINLPLib. |
| [Cutting circles from a smallest rectangle](../minlplib/circles_in_rectangle/README.md) | Radii and plates, from a paper (© Springer) | MINLPLib has the `kall_congruentcircles` and `kall_diffcircles` instances. Compare the numbers and credit MINLPLib. |
| [Cutting circles and polygons from a smallest rectangle](../minlplib/polygons_in_rectangle/README.md) | Sizes, from the same paper (© Springer) | MINLPLib has the `kall_circlespolygons` and `kall_circlesrectangles` instances. Compare the numbers and credit MINLPLib. |
| [Packing ellipsoids in a smallest box](../minlplib/ellipsoids_in_box/README.md) | Axes and boxes, from a paper by J. Kallrath | MINLPLib has the `kall_ellipsoids` instances. Compare the numbers and credit MINLPLib. |
| [Water distribution network design](../minlplib/water_network_design/README.md) | Pipes and nodes of `shamir` and `hanoi`, from the University of Bologna. `water` is in the table of the GAMS Model Library. | MINLPLib has `waternd_shamir` and `waternd_hanoi`. Compare the numbers and credit MINLPLib. |
| [Balanced groups](../miplib/balanced_groups/README.md) | Attributes of people, from R. Fourer's submission. Initials are replaced by numbers. | Replace with people that we make up, and compute new reference values. This also avoids data about real people. |
| [Timetable of a small college](../miplib/college_timetable/README.md) | Courses and rooms, from J. Friedman's model. Names of professors are left out. | Ask J. Friedman, or make up a small college. |
| [Pipe routing in a plant](../miplib/pipe_routing/README.md) | Boxes and pipes, from G. Belov's models | Ask G. Belov, or make up a small plant. |
| [Packing rectangles into the smallest square](../miplib/square_packing/README.md) | Sizes of rectangles, from X. Liu's model | Ask X. Liu, or use our own list of sizes. |
| [EnLight puzzle](../miplib/enlight_puzzle/README.md) | The lamps of one board, from A. Zymolka's submission | Use a board of our own as the default, or keep it as a small fact. |
| [Peg solitaire](../miplib/peg_solitaire/README.md) | The European board, which is a traditional game. The other boards are ours. | Keep. |
| [Watch schedule for a sailing crew](../miplib/sailing_watch_schedule/README.md) | A few numbers, from S. Orlowski's submission | Keep as facts, or ask S. Orlowski. |
| [Basketball season schedule](../miplib/basketball_season/README.md) | Rules and fixed games of a league, from J. P. Walser's page, which says "All rights reserved" for the model | Keep only if whoever approves the release agrees that these are facts. The model itself is ours. Otherwise make up a season. |
| [Strengthening roads before an earthquake](../miplib/road_strengthening/README.md) | Tables and map of a paper by S. Peeta and others | Keep as facts with the citation, or ask the publisher. |
| [Optimal control of opinions](../miplib/opinion_control/README.md) | A few numbers from a paper | Keep as facts with the citation. |

## 4. COPS

These problems only use a few numbers from the [COPS 3.0 report](https://www.mcs.anl.gov/~more/cops/cops3.pdf), and there is no table of data. **Suggested fix for all:** keep them with the citation. [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl) has versions of the COPS problems in Julia under the MIT license.

[Catalyst mixing](../cops/catalyst_mixing/README.md), [Elastic-plastic torsion](../cops/elastic_plastic_torsion/README.md), [Electrons on a sphere](../cops/electrons_on_a_sphere/README.md), [Flow in a channel](../cops/flow_in_a_channel/README.md), [Goddard rocket](../cops/goddard_rocket/README.md), [Hang glider](../cops/hang_glider/README.md), [Hanging chain](../cops/hanging_chain/README.md), [Journal bearing](../cops/journal_bearing/README.md), [Largest small polygon](../cops/largest_small_polygon/README.md), [Minimal surface with obstacle](../cops/minimal_surface_with_obstacle/README.md), [Optimal cam shape](../cops/optimal_cam_shape/README.md), [Particle steering](../cops/particle_steering/README.md), [Robot arm](../cops/robot_arm/README.md).

## Licenses to check again

- **QAPLIB:** the [quadratic assignment](../qaplib/quadratic_assignment/README.md) files are from a copy with the Apache License 2.0. It is by the authors of the copy, and QAPLIB itself states no license.
- **minlp.org:** our READMEs say that all its files have the license CC BY 3.0. The site refused an automated check of this in December 2026, so look at its [instructions](https://www.minlp.org/goals/instructions.php) by hand. The license asks for the names of the authors, a link to the license and a note about changes. The READMEs have these.
