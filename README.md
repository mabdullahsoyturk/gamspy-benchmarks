# Classic optimization benchmarks in GAMSPy

Readable [GAMSPy](https://gamspy.readthedocs.io/) models for the problems in well-known optimization benchmark libraries. The models load the instances of the libraries, or small ones that we made up, and are checked against reference values.

## Running the models

You need [uv](https://docs.astral.sh/uv/), which installs Python 3.15 and the latest GAMSPy release for you:

```bash
uv sync
uv run python or_library/set_covering/gamspy_model.py          # the default instance
uv run python or_library/set_covering/gamspy_model.py scpnre1  # another instance
```

Every model runs on its own. With no arguments, it solves its default instance, which is in the repo for all but 9 MIPLIB problems; those download it when it is first used. Other instances are downloaded when you name them, into the folder `.instances/`. Some models name their solver: CPLEX, CONOPT or SBB. The others use the default solver of GAMSPy for their model type: CPLEX, CONOPT, SBB or PATH. All of these come with GAMSPy.

## A problem folder

Each problem has its own folder, such as `or_library/set_covering/`. It has these files:

- `README.md`: the problem, its formulation, the results with their reference values, the source and the license of the data.
- `gamspy_model.py`: the model, readable from top to bottom. `main()` runs it from the command line, and in most folders `build_model(data)` returns the model.
- `data_loader.py`: reads an instance into Python data, usually with `load(...)`, which takes the name or the size of an instance. Ten problems have none, because they need only a few numbers or use the loader of another problem.
- `test_<folder>.py`: the tests.

Problems whose instances are files also have one or both of these:

- `data/`: a small instance. If we found no license for the files of a source, it is often one that we made up, and it is called `example`.
- `instances.csv`: the other instances, with the address and checksum of each file.

If the license of the data asks for a copy of its text, it is in `DATA_LICENSE`, in the folder of the problem or of the library.

The other problems keep their data in `data_loader.py`, build an instance from its size, or read shared files from `common/`.

### [TSPLIB](tsplib/README.md)

| Problem | Model type |
|---|---|
| [Symmetric TSP](tsplib/symmetric_tsp/README.md) | MIP |
| [Asymmetric TSP](tsplib/asymmetric_tsp/README.md) | MIP |
| [Hamiltonian cycle](tsplib/hamiltonian_cycle/README.md) | MIP |
| [Sequential ordering](tsplib/sequential_ordering/README.md) | MIP |
| [Capacitated vehicle routing](tsplib/capacitated_vehicle_routing/README.md) | MIP |

### [QAPLIB](qaplib/README.md)

| Problem | Model type |
|---|---|
| [Quadratic assignment](qaplib/quadratic_assignment/README.md) | MIQCP |

### [PSPLIB](psplib/README.md)

| Problem | Model type |
|---|---|
| [Single-mode RCPSP](psplib/single_mode_rcpsp/README.md) | MIP |
| [Multi-mode RCPSP](psplib/multi_mode_rcpsp/README.md) | MIP |
| [Resource investment](psplib/resource_investment/README.md) | MIP |

### [OR-Library](or_library/README.md)

#### Assignment, covering and partitioning

| Problem | Model type |
|---|---|
| [Assignment](or_library/assignment/README.md) | MIP, RMIP |
| [Generalized assignment](or_library/generalized_assignment/README.md) | MIP |
| [Set covering](or_library/set_covering/README.md) | MIP, RMIP |
| [Set partitioning](or_library/set_partitioning/README.md) | MIP, RMIP |
| [Equitable partitioning](or_library/equitable_partitioning/README.md) | MIP |
| [Graph coloring](or_library/graph_coloring/README.md) | MIP |
| [Crew scheduling](or_library/crew_scheduling/README.md) | MIP |
| [Timetabling](or_library/timetabling/README.md) | MIP |
| [Unconstrained binary quadratic programming](or_library/unconstrained_binary_quadratic_programming/README.md) | MIQCP |

#### Knapsack and bin packing

| Problem | Model type |
|---|---|
| [Multidimensional knapsack](or_library/multidimensional_knapsack/README.md) | MIP |
| [Multi-demand multidimensional knapsack](or_library/multi_demand_multidimensional_knapsack/README.md) | MIP |
| [One-dimensional bin packing](or_library/one_dimensional_bin_packing/README.md) | MIP |
| [Two-dimensional bin packing](or_library/two_dimensional_bin_packing/README.md) | MIP |

#### Cutting and packing

| Problem | Model type |
|---|---|
| [Assortment](or_library/assortment/README.md) | MIP |
| [Constrained guillotine cutting](or_library/constrained_guillotine_cutting/README.md) | MIP |
| [Constrained non-guillotine cutting](or_library/constrained_non_guillotine_cutting/README.md) | MIP |
| [Unconstrained guillotine cutting](or_library/unconstrained_guillotine_cutting/README.md) | MIP |
| [Strip packing](or_library/strip_packing/README.md) | MIP |
| [Unequal circles](or_library/unequal_circles/README.md) | MIQCP |
| [Unequal rectangles](or_library/unequal_rectangles/README.md) | MIQCP |
| [Boxes on shelves](or_library/boxes_on_shelves/README.md) | MIP |
| [Container loading](or_library/container_loading/README.md) | MIP |
| [Container loading with weight restrictions](or_library/container_loading_with_weights/README.md) | MIP |

#### Location

| Problem | Model type |
|---|---|
| [Capacitated warehouse location](or_library/capacitated_warehouse_location/README.md) | MIP |
| [Uncapacitated warehouse location](or_library/uncapacitated_warehouse_location/README.md) | MIP |
| [Uncapacitated p-median](or_library/uncapacitated_p_median/README.md) | MIP |
| [Capacitated p-median](or_library/capacitated_p_median/README.md) | MIP |
| [p-hub](or_library/p_hub/README.md) | MIP |

#### Scheduling

| Problem | Model type |
|---|---|
| [Job shop](or_library/job_shop/README.md) | MIP |
| [Flow shop](or_library/flow_shop/README.md) | MIP |
| [Open shop](or_library/open_shop/README.md) | MIP |
| [Hybrid reentrant shop](or_library/hybrid_reentrant_shop/README.md) | MIP |
| [Lot streaming](or_library/lot_streaming/README.md) | MIP |
| [Aircraft landing](or_library/aircraft_landing/README.md) | MIP |
| [Common due date](or_library/common_due_date/README.md) | MIP |
| [Weighted tardiness](or_library/weighted_tardiness/README.md) | MIP |
| [Shift minimization personnel task](or_library/shift_minimization/README.md) | MIP |

#### Routing

| Problem | Model type |
|---|---|
| [Period vehicle routing](or_library/period_vehicle_routing/README.md) | MIP |
| [Site-dependent multi-trip period routing](or_library/site_dependent_multi_trip_period_routing/README.md) | MIP |
| [Vehicle routing on a sparse feasibility graph](or_library/vehicle_routing_on_a_sparse_feasibility_graph/README.md) | MIP |
| [Two-echelon vehicle routing](or_library/two_echelon_vehicle_routing/README.md) | MIP |
| [Fixed areas](or_library/fixed_areas/README.md) | MIP |
| [Fixed routes](or_library/fixed_routes/README.md) | MIP |
| [Period traveling salesman](or_library/period_traveling_salesman/README.md) | MIP |

Single-period vehicle routing is the same problem as capacitated vehicle routing in TSPLIB, so its model is [there](tsplib/capacitated_vehicle_routing/README.md).

#### Networks, trees and paths

| Problem | Model type |
|---|---|
| [Capacitated minimal spanning tree](or_library/capacitated_minimal_spanning_tree/README.md) | MIP |
| [Edge-weighted k-cardinality tree](or_library/edge_weighted_k_cardinality_tree/README.md) | MIP |
| [Concave-cost network flow](or_library/concave_cost_network_flow/README.md) | MIP |
| [Resource-constrained shortest path](or_library/resource_constrained_shortest_path/README.md) | MIP |
| [Euclidean Steiner](or_library/euclidean_steiner/README.md) | MIQCP |
| [Rectilinear Steiner](or_library/rectilinear_steiner/README.md) | MIP |
| [Steiner problem in graphs](or_library/steiner_problem_in_graphs/README.md) | MIP |

#### Finance

| Problem | Model type |
|---|---|
| [Single-period portfolio optimization](or_library/single_period_portfolio_optimization/README.md) | MIQCP |
| [Multi-period portfolio optimization](or_library/multi_period_portfolio_optimization/README.md) | MIQCP |
| [Index tracking](or_library/index_tracking/README.md) | MIP |
| [Corporate structuring](or_library/corporate_structuring/README.md) | MIP |

#### Production, energy and other

| Problem | Model type |
|---|---|
| [Lot sizing](or_library/lot_sizing/README.md) | MIP |
| [Unit commitment](or_library/unit_commitment/README.md) | MIQCP |
| [Ore selection](or_library/ore_selection/README.md) | MIQCP |
| [Airport capacity](or_library/airport_capacity/README.md) | MIP |
| [Data envelopment analysis](or_library/data_envelopment_analysis/README.md) | LP |

### [COPS](cops/README.md)

#### Geometry and shapes

| Problem | Model type |
|---|---|
| [Largest small polygon](cops/largest_small_polygon/README.md) | NLP |
| [Electrons on a sphere](cops/electrons_on_a_sphere/README.md) | NLP |
| [Optimal cam shape](cops/optimal_cam_shape/README.md) | NLP |
| [Hanging chain](cops/hanging_chain/README.md) | NLP |

#### Parameter estimation

| Problem | Model type |
|---|---|
| [Isomerization of α-pinene](cops/isomerization_of_alpha_pinene/README.md) | NLP |
| [Marine population dynamics](cops/marine_population_dynamics/README.md) | NLP |
| [Catalytic cracking of gas oil](cops/catalytic_cracking_of_gas_oil/README.md) | NLP |
| [Methanol to hydrocarbons](cops/methanol_to_hydrocarbons/README.md) | NLP |

#### Optimal control

| Problem | Model type |
|---|---|
| [Robot arm](cops/robot_arm/README.md) | NLP |
| [Particle steering](cops/particle_steering/README.md) | NLP |
| [Goddard rocket](cops/goddard_rocket/README.md) | NLP |
| [Hang glider](cops/hang_glider/README.md) | NLP |
| [Catalyst mixing](cops/catalyst_mixing/README.md) | NLP |

#### Boundary value problems

| Problem | Model type |
|---|---|
| [Flow in a channel](cops/flow_in_a_channel/README.md) | CNS |
| [Elastic-plastic torsion](cops/elastic_plastic_torsion/README.md) | QCP |
| [Journal bearing](cops/journal_bearing/README.md) | QCP |
| [Minimal surface with obstacle](cops/minimal_surface_with_obstacle/README.md) | NLP |

#### Mesh smoothing

| Problem | Model type |
|---|---|
| [Triangular mesh smoothing](cops/triangular_mesh_smoothing/README.md) | NLP |
| [Tetrahedral mesh smoothing](cops/tetrahedral_mesh_smoothing/README.md) | NLP |

#### Transition states

| Problem | Model type |
|---|---|
| [Lane-Emden transition states](cops/lane_emden_transition_states/README.md) | NLP |
| [Dirichlet transition states](cops/dirichlet_transition_states/README.md) | NLP |
| [Henon transition states](cops/henon_transition_states/README.md) | NLP |

### [MINLPLib](minlplib/README.md)

#### Chemical and process engineering

| Problem | Model type |
|---|---|
| [Chemical equilibrium of a gas mixture](minlplib/chemical_equilibrium/README.md) | NLP |
| [Multiproduct batch plant design](minlplib/batch_plant_design/README.md) | MINLP |
| [Heat exchanger network synthesis](minlplib/heat_exchanger_network/README.md) | MINLP |
| [Nonsharp distillation sequences](minlplib/nonsharp_distillation/README.md) | MIQCP |
| [Feed tray location in a distillation column](minlplib/feed_tray_location/README.md) | MINLP |
| [Hydrodealkylation of toluene](minlplib/toluene_hydrodealkylation/README.md) | MINLP |
| [Batch plant design under uncertain demand](minlplib/uncertain_batch_plant_design/README.md) | NLP |
| [Phase equilibrium by Gibbs energy minimization](minlplib/phase_equilibrium/README.md) | NLP |
| [Phase stability by tangent plane distance](minlplib/phase_stability/README.md) | NLP |
| [Homogeneous azeotropes](minlplib/homogeneous_azeotropes/README.md) | NLP |
| [Reactor network synthesis](minlplib/reactor_network_synthesis/README.md) | NLP |
| [Batch plant design with intermediate storage](minlplib/batch_plant_storage/README.md) | MINLP, MIP |
| [Distillation sequence design](minlplib/distillation_sequence_design/README.md) | CNS, MIP |
| [Reactor choice for a product portfolio](minlplib/reactor_choice/README.md) | MIP |
| [Pump configuration](minlplib/pump_configuration/README.md) | MINLP |
| [Tank size design](minlplib/tank_size_design/README.md) | MINLP |

#### Pooling, blending and water

| Problem | Model type |
|---|---|
| [Chance-constrained feed mix](minlplib/feed_mix/README.md) | NLP |
| [Pooling](minlplib/pooling/README.md) | NLP |
| [Generalized pooling](minlplib/generalized_pooling/README.md) | MIP, RMINLP |
| [Pooling with emission limits](minlplib/emission_pooling/README.md) | DNLP |
| [Multiperiod blending](minlplib/multiperiod_blending/README.md) | MIQCP, MIP |
| [Water distribution network design](minlplib/water_network_design/README.md) | NLP, MINLP |
| [Integrated process water network](minlplib/process_water_network/README.md) | MINLP |
| [Water treatment network design](minlplib/water_treatment_network_design/README.md) | MINLP |
| [Water levels of lakes](minlplib/lake_levels/README.md) | NLP |

#### Energy and power

| Problem | Model type |
|---|---|
| [Economic load dispatch](minlplib/economic_load_dispatch/README.md) | QCP |
| [Fuel scheduling and unit commitment](minlplib/fuel_scheduling/README.md) | MIQCP |
| [Hydrothermal scheduling](minlplib/hydrothermal_scheduling/README.md) | QCP |
| [Cascaded hydro scheduling](minlplib/hydro_scheduling/README.md) | MIQCP, MIP |
| [AC optimal power flow](minlplib/ac_optimal_power_flow/README.md) | NLP |
| [Optimal transmission switching](minlplib/optimal_transmission_switching/README.md) | MINLP |
| [Nuclear reactor reload pattern](minlplib/nuclear_reactor_reload/README.md) | MINLP, RMINLP |
| [Trigeneration with a heat exchanger network](minlplib/trigeneration/README.md) | MINLP |
| [Gas pipeline design with compressors](minlplib/gas_pipeline_design/README.md) | MINLP |
| [Gas transmission in Belgium](minlplib/gas_transmission_in_belgium/README.md) | NLP |
| [Stationary gas network validation](minlplib/gas_network_validation/README.md) | MINLP |

#### Economics, finance and marketing

| Problem | Model type |
|---|---|
| [Substitution and structural change](minlplib/structural_change/README.md) | NLP |
| [Agricultural sector model](minlplib/agricultural_sector_model/README.md) | QCP |
| [Household consumption and work](minlplib/household_consumption/README.md) | NLP |
| [Optimal economic growth](minlplib/optimal_economic_growth/README.md) | NLP |
| [Market equilibrium with activity analysis](minlplib/market_equilibrium/README.md) | MCP |
| [General equilibrium model of Korea](minlplib/korea_equilibrium/README.md) | CNS |
| [General equilibrium model of Cameroon](minlplib/cameroon_equilibrium/README.md) | CNS |
| [General equilibrium model of India](minlplib/india_equilibrium/README.md) | CNS |
| [Social accounting matrix balancing](minlplib/social_accounting_matrix/README.md) | NLP |
| [Energy and economy of the USA](minlplib/usa_energy_economy/README.md) | NLP |
| [Oil trade and production of OPEC](minlplib/opec_oil_trade/README.md) | NLP |
| [Worst case of an option portfolio](minlplib/option_portfolio/README.md) | NLP |
| [Product positioning](minlplib/product_positioning/README.md) | MIQCP |

#### Engineering design

| Problem | Model type |
|---|---|
| [Gear train design](minlplib/gear_train_design/README.md) | MIP |
| [Coil spring design](minlplib/coil_spring_design/README.md) | MINLP |
| [Winding factor of electrical machines](minlplib/winding_factor/README.md) | MINLP |
| [Launch vehicle design](minlplib/launch_vehicle_design/README.md) | NLP |
| [Bulkhead design of an oil tanker](minlplib/bulkhead_design/README.md) | NLP |
| [Space truss design](minlplib/space_truss_design/README.md) | MIQCP |

#### Scheduling and supply chains

| Problem | Model type |
|---|---|
| [Machine selection in just-in-time flow shops](minlplib/just_in_time_flow_shop/README.md) | MIQCP |
| [Cycle stock with few replenishments](minlplib/cycle_stock/README.md) | MIP |
| [Cyclic scheduling of furnaces with decaying performance](minlplib/furnace_scheduling/README.md) | MIP |
| [Crude oil operations scheduling](minlplib/crude_oil_scheduling/README.md) | MIP, RMINLP |
| [Periodic scheduling of continuous multiproduct plants](minlplib/periodic_scheduling/README.md) | MINLP |
| [Cyclic scheduling and control of a multiproduct reactor](minlplib/reactor_scheduling_control/README.md) | NLP |
| [Procurement contract selection](minlplib/contract_selection/README.md) | MIP |
| [Supply chain design with stochastic inventory](minlplib/stochastic_inventory_design/README.md) | MIQCP |
| [Multi-commodity facility location](minlplib/multi_commodity_facility_location/README.md) | MINLP |

#### Geometry, packing, cutting and layout

| Problem | Model type |
|---|---|
| [Kissing number](minlplib/kissing_number/README.md) | NLP |
| [Points in a square](minlplib/points_in_a_square/README.md) | NLP |
| [Circle packing for a planar graph](minlplib/planar_graph_circle_packing/README.md) | NLP |
| [Largest inscribed square](minlplib/largest_inscribed_square/README.md) | DNLP |
| [Cutting circles from a smallest rectangle](minlplib/circles_in_rectangle/README.md) | QCP |
| [Cutting circles and polygons from a smallest rectangle](minlplib/polygons_in_rectangle/README.md) | QCP |
| [Packing ellipsoids in a smallest box](minlplib/ellipsoids_in_box/README.md) | NLP |
| [Recursive circle packing](minlplib/recursive_circle_packing/README.md) | MIP, NLP |
| [Trim loss minimization](minlplib/trim_loss_minimization/README.md) | MIQCP, MIP |
| [Carton board cutting stock](minlplib/carton_cutting_stock/README.md) | MIP |
| [Single-row facility layout](minlplib/single_row_layout/README.md) | MIP |
| [Farm layout](minlplib/farm_layout/README.md) | MIQCP |
| [Safety layout](minlplib/safety_layout/README.md) | MIQCP |
| [Constrained layout](minlplib/constrained_layout/README.md) | MIQCP |

#### Networks and routing

| Problem | Model type |
|---|---|
| [Road network design](minlplib/road_network_design/README.md) | LP, NLP |
| [Delay-constrained routing](minlplib/delay_constrained_routing/README.md) | MIQCP |
| [Telecommunication network design with shared protection](minlplib/shared_protection_network/README.md) | MIP |
| [Nonlinear network design](minlplib/nonlinear_network_design/README.md) | MIQCP |
| [Traveling salesman problem with neighborhoods](minlplib/tsp_with_neighborhoods/README.md) | MIQCP |

#### Combinatorics and assignment

| Problem | Model type |
|---|---|
| [Low autocorrelated binary sequences](minlplib/autocorrelated_sequences/README.md) | MIP |
| [Maximum determinant of a binary matrix](minlplib/maximum_determinant/README.md) | MIP |
| [Bipartite crossing minimization](minlplib/crossing_minimization/README.md) | MIQCP |
| [Minimum partition of a graph](minlplib/graph_partitioning/README.md) | MIP |
| [Minimizing breaks in sports tournaments](minlplib/tournament_breaks/README.md) | MIP |
| [Maximum cut](minlplib/maximum_cut/README.md) | MIP |
| [Generalized quadratic assignment](minlplib/generalized_quadratic_assignment/README.md) | MIQCP |
| [Cross-dock door assignment](minlplib/cross_dock_door_assignment/README.md) | MIP |
| [Radio link frequency assignment](minlplib/radio_link_frequency_assignment/README.md) | MIP |
| [Sensor placement](minlplib/sensor_placement/README.md) | MIQCP |

#### Optimal control

| Problem | Model type |
|---|---|
| [Cascading tanks](minlplib/cascading_tanks/README.md) | MINLP |
| [Hybrid dynamic system control](minlplib/hybrid_dynamic_system_control/README.md) | MINLP |
| [Particle control with bounded force](minlplib/particle_control/README.md) | QCP |
| [Damped spring and mass control](minlplib/spring_control/README.md) | QCP |
| [Train control with minimum energy](minlplib/train_control/README.md) | QCP |
| [Spacecraft orientation](minlplib/spacecraft_orientation/README.md) | NLP |
| [Truck and trailer backing up](minlplib/truck_and_trailer_backing_up/README.md) | NLP |
| [Parabolic boundary control](minlplib/parabolic_boundary_control/README.md) | QCP |

#### Statistics and science

| Problem | Model type |
|---|---|
| [Maximum likelihood of blood pressure groups](minlplib/blood_pressure_groups/README.md) | NLP |
| [Parameter estimation with errors in all variables](minlplib/parameter_estimation/README.md) | NLP |
| [Molecular clusters](minlplib/molecular_clusters/README.md) | NLP |
| [Crystal structure from X-ray data](minlplib/crystal_structure/README.md) | MIP |
| [Optimization over a trained Kolmogorov-Arnold network](minlplib/kolmogorov_arnold_network/README.md) | MINLP |

### [MIPLIB 2017](miplib/README.md)

#### Puzzles and recreational mathematics

| Problem | Model type |
|---|---|
| [EnLight puzzle](miplib/enlight_puzzle/README.md) | MIP |
| [Squaring the square](miplib/squaring_the_square/README.md) | MIP |
| [Queens that attack at most one other queen](miplib/queens_one_attack/README.md) | MIP |
| [Two copies of each letter at a fixed distance](miplib/letters_at_fixed_distance/README.md) | MIP |
| [Two-coloring of Pythagorean triples](miplib/pythagorean_triples/README.md) | MIP |
| [Peg solitaire](miplib/peg_solitaire/README.md) | MIP |
| [Packing cubes into the smallest box](miplib/cubes_in_smallest_box/README.md) | MIP |
| [Golomb ruler](miplib/golomb_ruler/README.md) | MIP |
| [Fillomino puzzle](miplib/fillomino/README.md) | MIP |
| [Numberlink puzzle](miplib/numberlink/README.md) | MIP |

#### Graphs and combinatorics

| Problem | Model type |
|---|---|
| [Fast matrix multiplication](miplib/fast_matrix_multiplication/README.md) | MIP |
| [Maximum independent set in code graphs](miplib/independent_set/README.md) | MIP |
| [Treewidth of a graph](miplib/treewidth/README.md) | MIP |
| [Pathwidth of a graph](miplib/pathwidth/README.md) | MIP |
| [Genus of a graph](miplib/graph_genus/README.md) | MIP |
| [Diameter-constrained minimum spanning tree](miplib/diameter_constrained_tree/README.md) | MIP |
| [Assigning people to balanced groups](miplib/balanced_groups/README.md) | MIP |
| [Free pizza vouchers](miplib/free_pizza/README.md) | MIP |

#### Scheduling and timetabling

| Problem | Model type |
|---|---|
| [Watch schedule for a sailing crew](miplib/sailing_watch_schedule/README.md) | MIP |
| [Cumulative scheduling](miplib/cumulative_scheduling/README.md) | MIP |
| [Flexible job shop scheduling](miplib/flexible_job_shop/README.md) | MIP |
| [Multi-skilled project scheduling](miplib/multi_skilled_project/README.md) | MIP |
| [Group, facility and day scheduling](miplib/group_facility_day_scheduling/README.md) | MIP |
| [Train rescheduling after a delay](miplib/train_rescheduling/README.md) | MIP |
| [Ship scheduling with tides and tugs](miplib/ship_scheduling/README.md) | MIP |
| [Handball league schedule](miplib/handball_league/README.md) | MIP |
| [Basketball season schedule](miplib/basketball_season/README.md) | MIP |
| [Timetable of a small college](miplib/college_timetable/README.md) | MIP |
| [Curriculum-based course timetabling](miplib/curriculum_timetabling/README.md) | MIP |
| [High school timetabling](miplib/school_timetabling/README.md) | MIP |
| [Nurse rostering](miplib/nurse_rostering/README.md) | MIP |

#### Routing, logistics and networks

| Problem | Model type |
|---|---|
| [Collecting the most gold within a fuel limit](miplib/gold_collection/README.md) | MIP |
| [Minimum number of toll booths](miplib/toll_booths/README.md) | MIP |
| [Strengthening roads before an earthquake](miplib/road_strengthening/README.md) | MIP |
| [Capacitated network design with link modules](miplib/network_design/README.md) | MIP |
| [Pipe routing in a plant](miplib/pipe_routing/README.md) | MIP |
| [Maritime inventory routing](miplib/maritime_inventory_routing/README.md) | MIP |

#### Planning, packing and configuration

| Problem | Model type |
|---|---|
| [Cash management for cash machines](miplib/cash_management/README.md) | MIP, RMIP |
| [Lot sizing with product families](miplib/family_lot_sizing/README.md) | MIP |
| [Bin packing with contiguity](miplib/contiguous_bin_packing/README.md) | MIP |
| [Packing rectangles into the smallest square](miplib/square_packing/README.md) | MIP |
| [Rack configuration](miplib/rack_configuration/README.md) | MIP |

#### Data, computing and science

| Problem | Model type |
|---|---|
| [Data-driven scoring systems](miplib/scoring_systems/README.md) | MIP |
| [Pattern set mining](miplib/pattern_set_mining/README.md) | MIP |
| [Linear-to-program synthesis](miplib/linear_to_program/README.md) | MIP |
| [Decomposition of a radiation therapy matrix](miplib/radiation_therapy/README.md) | MIP |
| [Differential attack on AES](miplib/aes_differential_attack/README.md) | MIP |
| [Protein design](miplib/protein_design/README.md) | MIP |
| [Optimal control of opinions](miplib/opinion_control/README.md) | MIP |

### Tests

```bash
uv run pytest                                   # the shared code
uv run pytest or_library/set_covering           # one problem
uv run pytest or_library -m "not full_license"  # a library, without the large instances
```

Where possible, a test solves an instance and compares the result with a reference value: a published value, a value that a solver proved optimal, a value computed without the model, or a range from known bounds, in this order of preference. Integer objectives must match exactly, others within a relative 1e-4. Some tests check a feasible solution or a known solution instead. Tests have these marks:

- `full_license`: the instance is larger than the demo limits. Without a full license, these tests fail, so add `-m "not full_license"` to the commands above.
- `download`: the instance is downloaded when the test first runs.
- `global_solver`: the test needs BARON and SCIP, and is skipped when they are missing.

## License

The code is available under the [MIT License](LICENSE). Instance data keeps its original license, which is stated in each problem's README. Many sources state no license: [docs/data-licenses.md](docs/data-licenses.md) lists the problems whose committed data comes from such a source.
