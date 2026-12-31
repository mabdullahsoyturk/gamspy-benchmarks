# MINLPLib

[MINLPLib](https://www.minlplib.org/) is a library of mixed-integer and continuous nonlinear problems, with the best known value and bound of each instance [1]. Its files are flat: they list each variable and constraint, without the sets and tables of the model. So the models here are built from the source of each problem instead: the GAMS Model Library, minlp.org, CUTEst, Pyomo, papers and other collections. Only problems whose source data is public are here; see [the findings](../docs/research/minlplib.md) and [ADR 0001](../docs/adr/0001-build-only-from-source-data.md).

This folder has GAMSPy models for 106 of its problems. Each one reads its instance data and checks its result against a reference value. Each problem has its own README with the formulation, the results and the sources.

## Data and license

The license of the data depends on the source. For example, minlp.org and GasLib use CC BY 3.0, CUTEst and Pyomo have BSD licenses, and many sources state no license. Each README names the source, and its license if one is stated.

## Problems

Where a problem has two model types, it uses both: for example a relaxation and the full model, a second model for some instances, or one only in the tests. Its README explains how. The default run is the run without arguments, `uv run python minlplib/<problem>/gamspy_model.py`, which solves the default instance. This instance is in the repo. We checked it with GAMSPy 1.31.1 and its demo license, which allows 2,000 variables and 2,000 constraints for linear models and 1,000 for others. The default run fits this license for 103 of the 106 problems. The README of each problem says which instances need a full license.

### Chemical and process engineering

| Problem | Model type |
|---|---|
| [Chemical equilibrium of a gas mixture](chemical_equilibrium/README.md) | NLP |
| [Multiproduct batch plant design](batch_plant_design/README.md) | MINLP |
| [Heat exchanger network synthesis](heat_exchanger_network/README.md) | MINLP |
| [Nonsharp distillation sequences](nonsharp_distillation/README.md) | MIQCP |
| [Feed tray location in a distillation column](feed_tray_location/README.md) | MINLP |
| [Hydrodealkylation of toluene](toluene_hydrodealkylation/README.md) | MINLP |
| [Batch plant design under uncertain demand](uncertain_batch_plant_design/README.md) | NLP |
| [Phase equilibrium by Gibbs energy minimization](phase_equilibrium/README.md) | NLP |
| [Phase stability by tangent plane distance](phase_stability/README.md) | NLP |
| [Homogeneous azeotropes](homogeneous_azeotropes/README.md) | NLP |
| [Reactor network synthesis](reactor_network_synthesis/README.md) | NLP |
| [Batch plant design with intermediate storage](batch_plant_storage/README.md) | MINLP, MIP |
| [Distillation sequence design](distillation_sequence_design/README.md) | CNS, MIP |
| [Reactor choice for a product portfolio](reactor_choice/README.md) | MIP |
| [Pump configuration](pump_configuration/README.md) | MINLP |
| [Tank size design](tank_size_design/README.md) | MINLP |

### Pooling, blending and water

| Problem | Model type |
|---|---|
| [Chance-constrained feed mix](feed_mix/README.md) | NLP |
| [Pooling](pooling/README.md) | NLP |
| [Generalized pooling](generalized_pooling/README.md) | MIP, RMINLP |
| [Pooling with emission limits](emission_pooling/README.md) | DNLP |
| [Multiperiod blending](multiperiod_blending/README.md) | MIQCP, MIP |
| [Water distribution network design](water_network_design/README.md) | NLP, MINLP |
| [Integrated process water network](process_water_network/README.md) | MINLP |
| [Water treatment network design](water_treatment_network_design/README.md) | MINLP |
| [Water levels of lakes](lake_levels/README.md) | NLP |

### Energy and power

| Problem | Model type |
|---|---|
| [Economic load dispatch](economic_load_dispatch/README.md) | QCP |
| [Fuel scheduling and unit commitment](fuel_scheduling/README.md) | MIQCP |
| [Hydrothermal scheduling](hydrothermal_scheduling/README.md) | QCP |
| [Cascaded hydro scheduling](hydro_scheduling/README.md) | MIQCP, MIP |
| [AC optimal power flow](ac_optimal_power_flow/README.md) | NLP |
| [Optimal transmission switching](optimal_transmission_switching/README.md) | MINLP |
| [Nuclear reactor reload pattern](nuclear_reactor_reload/README.md) | MINLP, RMINLP |
| [Trigeneration with a heat exchanger network](trigeneration/README.md) | MINLP |
| [Gas pipeline design with compressors](gas_pipeline_design/README.md) | MINLP |
| [Gas transmission in Belgium](gas_transmission_in_belgium/README.md) | NLP |
| [Stationary gas network validation](gas_network_validation/README.md) | MINLP |

### Economics, finance and marketing

| Problem | Model type |
|---|---|
| [Substitution and structural change](structural_change/README.md) | NLP |
| [Agricultural sector model](agricultural_sector_model/README.md) | QCP |
| [Household consumption and work](household_consumption/README.md) | NLP |
| [Optimal economic growth](optimal_economic_growth/README.md) | NLP |
| [Market equilibrium with activity analysis](market_equilibrium/README.md) | MCP |
| [General equilibrium model of Korea](korea_equilibrium/README.md) | CNS |
| [General equilibrium model of Cameroon](cameroon_equilibrium/README.md) | CNS |
| [General equilibrium model of India](india_equilibrium/README.md) | CNS |
| [Social accounting matrix balancing](social_accounting_matrix/README.md) | NLP |
| [Energy and economy of the USA](usa_energy_economy/README.md) | NLP |
| [Oil trade and production of OPEC](opec_oil_trade/README.md) | NLP |
| [Worst case of an option portfolio](option_portfolio/README.md) | NLP |
| [Product positioning](product_positioning/README.md) | MIQCP |

### Engineering design

| Problem | Model type |
|---|---|
| [Gear train design](gear_train_design/README.md) | MIP |
| [Coil spring design](coil_spring_design/README.md) | MINLP |
| [Winding factor of electrical machines](winding_factor/README.md) | MINLP |
| [Launch vehicle design](launch_vehicle_design/README.md) | NLP |
| [Bulkhead design of an oil tanker](bulkhead_design/README.md) | NLP |
| [Space truss design](space_truss_design/README.md) | MIQCP |

### Scheduling and supply chains

| Problem | Model type |
|---|---|
| [Machine selection in just-in-time flow shops](just_in_time_flow_shop/README.md) | MIQCP |
| [Cycle stock with few replenishments](cycle_stock/README.md) | MIP |
| [Cyclic scheduling of furnaces with decaying performance](furnace_scheduling/README.md) | MIP |
| [Crude oil operations scheduling](crude_oil_scheduling/README.md) | MIP, RMINLP |
| [Periodic scheduling of continuous multiproduct plants](periodic_scheduling/README.md) | MINLP |
| [Cyclic scheduling and control of a multiproduct reactor](reactor_scheduling_control/README.md) | NLP |
| [Procurement contract selection](contract_selection/README.md) | MIP |
| [Supply chain design with stochastic inventory](stochastic_inventory_design/README.md) | MIQCP |
| [Multi-commodity facility location](multi_commodity_facility_location/README.md) | MINLP |

### Geometry, packing, cutting and layout

| Problem | Model type |
|---|---|
| [Kissing number](kissing_number/README.md) | NLP |
| [Points in a square](points_in_a_square/README.md) | NLP |
| [Circle packing for a planar graph](planar_graph_circle_packing/README.md) | NLP |
| [Largest inscribed square](largest_inscribed_square/README.md) | DNLP |
| [Cutting circles from a smallest rectangle](circles_in_rectangle/README.md) | QCP |
| [Cutting circles and polygons from a smallest rectangle](polygons_in_rectangle/README.md) | QCP |
| [Packing ellipsoids in a smallest box](ellipsoids_in_box/README.md) | NLP |
| [Recursive circle packing](recursive_circle_packing/README.md) | MIP, NLP |
| [Trim loss minimization](trim_loss_minimization/README.md) | MIQCP, MIP |
| [Carton board cutting stock](carton_cutting_stock/README.md) | MIP |
| [Single-row facility layout](single_row_layout/README.md) | MIP |
| [Farm layout](farm_layout/README.md) | MIQCP |
| [Safety layout](safety_layout/README.md) | MIQCP |
| [Constrained layout](constrained_layout/README.md) | MIQCP |

### Networks and routing

| Problem | Model type |
|---|---|
| [Road network design](road_network_design/README.md) | LP, NLP |
| [Delay-constrained routing](delay_constrained_routing/README.md) | MIQCP |
| [Telecommunication network design with shared protection](shared_protection_network/README.md) | MIP |
| [Nonlinear network design](nonlinear_network_design/README.md) | MIQCP |
| [Traveling salesman problem with neighborhoods](tsp_with_neighborhoods/README.md) | MIQCP |

### Combinatorics and assignment

| Problem | Model type |
|---|---|
| [Low autocorrelated binary sequences](autocorrelated_sequences/README.md) | MIP |
| [Maximum determinant of a binary matrix](maximum_determinant/README.md) | MIP |
| [Bipartite crossing minimization](crossing_minimization/README.md) | MIQCP |
| [Minimum partition of a graph](graph_partitioning/README.md) | MIP |
| [Minimizing breaks in sports tournaments](tournament_breaks/README.md) | MIP |
| [Maximum cut](maximum_cut/README.md) | MIP |
| [Generalized quadratic assignment](generalized_quadratic_assignment/README.md) | MIQCP |
| [Cross-dock door assignment](cross_dock_door_assignment/README.md) | MIP |
| [Radio link frequency assignment](radio_link_frequency_assignment/README.md) | MIP |
| [Sensor placement](sensor_placement/README.md) | MIQCP |

### Optimal control

| Problem | Model type |
|---|---|
| [Cascading tanks](cascading_tanks/README.md) | MINLP |
| [Hybrid dynamic system control](hybrid_dynamic_system_control/README.md) | MINLP |
| [Particle control with bounded force](particle_control/README.md) | QCP |
| [Damped spring and mass control](spring_control/README.md) | QCP |
| [Train control with minimum energy](train_control/README.md) | QCP |
| [Spacecraft orientation](spacecraft_orientation/README.md) | NLP |
| [Truck and trailer backing up](truck_and_trailer_backing_up/README.md) | NLP |
| [Parabolic boundary control](parabolic_boundary_control/README.md) | QCP |

### Statistics and science

| Problem | Model type |
|---|---|
| [Maximum likelihood of blood pressure groups](blood_pressure_groups/README.md) | NLP |
| [Parameter estimation with errors in all variables](parameter_estimation/README.md) | NLP |
| [Molecular clusters](molecular_clusters/README.md) | NLP |
| [Crystal structure from X-ray data](crystal_structure/README.md) | MIP |
| [Optimization over a trained Kolmogorov-Arnold network](kolmogorov_arnold_network/README.md) | MINLP |

## References

1. M. R. Bussieck, A. S. Drud and A. Meeraus, ["MINLPLib—A Collection of Test Models for Mixed-Integer Nonlinear Programming"](https://doi.org/10.1287/ijoc.15.1.114.15159), *INFORMS Journal on Computing* 15 (2003), 114–119.
