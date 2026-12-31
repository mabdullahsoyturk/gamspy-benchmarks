# OR-Library

[OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/info.html) is a collection of test data for many problems of operations research, started by John E. Beasley in 1990 [1]: assignment, covering, packing and cutting, location, scheduling, routing and more. Most problems link to the paper that introduced the data and its best known values.

This folder has GAMSPy models for 60 of its problems. Each one reads its instance data and checks its result against a reference value. Each problem has its own README with the formulation, the results and the sources.

## Data and license

The data of OR-Library has the MIT license, as [DATA_LICENSE](DATA_LICENSE) states. Four problems use data that OR-Library doesn't hold itself, and their sources state no license: edge-weighted k-cardinality tree, lot sizing, period traveling salesman and period vehicle routing. Their default instances are small ones that we made up. Their READMEs give the details.

## Problems

Where a problem has two model types, it uses both: for example a relaxation and the full model, a second model for some instances, or one only in the tests. Its README explains how. The default run is the run without arguments, `uv run python or_library/<problem>/gamspy_model.py`, which solves the default instance. This instance is in the repo. We checked it with GAMSPy 1.31.1 and its demo license, which allows 2,000 variables and 2,000 constraints for linear models and 1,000 for others. The default run fits this license for 53 of the 60 problems. The README of each problem says which instances need a full license.

### Assignment, covering and partitioning

| Problem | Model type |
|---|---|
| [Assignment](assignment/README.md) | MIP, RMIP |
| [Generalized assignment](generalized_assignment/README.md) | MIP |
| [Set covering](set_covering/README.md) | MIP, RMIP |
| [Set partitioning](set_partitioning/README.md) | MIP, RMIP |
| [Equitable partitioning](equitable_partitioning/README.md) | MIP |
| [Graph coloring](graph_coloring/README.md) | MIP |
| [Crew scheduling](crew_scheduling/README.md) | MIP |
| [Timetabling](timetabling/README.md) | MIP |
| [Unconstrained binary quadratic programming](unconstrained_binary_quadratic_programming/README.md) | MIQCP |

### Knapsack and bin packing

| Problem | Model type |
|---|---|
| [Multidimensional knapsack](multidimensional_knapsack/README.md) | MIP |
| [Multi-demand multidimensional knapsack](multi_demand_multidimensional_knapsack/README.md) | MIP |
| [One-dimensional bin packing](one_dimensional_bin_packing/README.md) | MIP |
| [Two-dimensional bin packing](two_dimensional_bin_packing/README.md) | MIP |

### Cutting and packing

| Problem | Model type |
|---|---|
| [Assortment](assortment/README.md) | MIP |
| [Constrained guillotine cutting](constrained_guillotine_cutting/README.md) | MIP |
| [Constrained non-guillotine cutting](constrained_non_guillotine_cutting/README.md) | MIP |
| [Unconstrained guillotine cutting](unconstrained_guillotine_cutting/README.md) | MIP |
| [Strip packing](strip_packing/README.md) | MIP |
| [Unequal circles](unequal_circles/README.md) | MIQCP |
| [Unequal rectangles](unequal_rectangles/README.md) | MIQCP |
| [Boxes on shelves](boxes_on_shelves/README.md) | MIP |
| [Container loading](container_loading/README.md) | MIP |
| [Container loading with weight restrictions](container_loading_with_weights/README.md) | MIP |

### Location

| Problem | Model type |
|---|---|
| [Capacitated warehouse location](capacitated_warehouse_location/README.md) | MIP |
| [Uncapacitated warehouse location](uncapacitated_warehouse_location/README.md) | MIP |
| [Uncapacitated p-median](uncapacitated_p_median/README.md) | MIP |
| [Capacitated p-median](capacitated_p_median/README.md) | MIP |
| [p-hub](p_hub/README.md) | MIP |

### Scheduling

| Problem | Model type |
|---|---|
| [Job shop](job_shop/README.md) | MIP |
| [Flow shop](flow_shop/README.md) | MIP |
| [Open shop](open_shop/README.md) | MIP |
| [Hybrid reentrant shop](hybrid_reentrant_shop/README.md) | MIP |
| [Lot streaming](lot_streaming/README.md) | MIP |
| [Aircraft landing](aircraft_landing/README.md) | MIP |
| [Common due date](common_due_date/README.md) | MIP |
| [Weighted tardiness](weighted_tardiness/README.md) | MIP |
| [Shift minimization personnel task](shift_minimization/README.md) | MIP |

### Routing

| Problem | Model type |
|---|---|
| [Period vehicle routing](period_vehicle_routing/README.md) | MIP |
| [Site-dependent multi-trip period routing](site_dependent_multi_trip_period_routing/README.md) | MIP |
| [Vehicle routing on a sparse feasibility graph](vehicle_routing_on_a_sparse_feasibility_graph/README.md) | MIP |
| [Two-echelon vehicle routing](two_echelon_vehicle_routing/README.md) | MIP |
| [Fixed areas](fixed_areas/README.md) | MIP |
| [Fixed routes](fixed_routes/README.md) | MIP |
| [Period traveling salesman](period_traveling_salesman/README.md) | MIP |

Single-period vehicle routing is the same problem as capacitated vehicle routing in TSPLIB, so its model is [there](../tsplib/capacitated_vehicle_routing/README.md).

### Networks, trees and paths

| Problem | Model type |
|---|---|
| [Capacitated minimal spanning tree](capacitated_minimal_spanning_tree/README.md) | MIP |
| [Edge-weighted k-cardinality tree](edge_weighted_k_cardinality_tree/README.md) | MIP |
| [Concave-cost network flow](concave_cost_network_flow/README.md) | MIP |
| [Resource-constrained shortest path](resource_constrained_shortest_path/README.md) | MIP |
| [Euclidean Steiner](euclidean_steiner/README.md) | MIQCP |
| [Rectilinear Steiner](rectilinear_steiner/README.md) | MIP |
| [Steiner problem in graphs](steiner_problem_in_graphs/README.md) | MIP |

### Finance

| Problem | Model type |
|---|---|
| [Single-period portfolio optimization](single_period_portfolio_optimization/README.md) | MIQCP |
| [Multi-period portfolio optimization](multi_period_portfolio_optimization/README.md) | MIQCP |
| [Index tracking](index_tracking/README.md) | MIP |
| [Corporate structuring](corporate_structuring/README.md) | MIP |

### Production, energy and other

| Problem | Model type |
|---|---|
| [Lot sizing](lot_sizing/README.md) | MIP |
| [Unit commitment](unit_commitment/README.md) | MIQCP |
| [Ore selection](ore_selection/README.md) | MIQCP |
| [Airport capacity](airport_capacity/README.md) | MIP |
| [Data envelopment analysis](data_envelopment_analysis/README.md) | LP |

## References

1. J. E. Beasley, ["OR-Library: distributing test problems by electronic mail"](https://doi.org/10.1057/jors.1990.166), *Journal of the Operational Research Society* 41 (1990), 1069–1072.
