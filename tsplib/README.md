# TSPLIB

[TSPLIB](http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/) is a library of traveling salesman and related routing problems, collected by Gerhard Reinelt [1] and hosted by the University of Heidelberg. It also lists the best known tour length of each instance.

This folder has GAMSPy models for 5 of its problems. Each one reads its instance data and checks its result against a reference value. Each problem has its own README with the formulation, the results and the sources.

## Data and license

The instances are downloaded from [a copy on GitHub](https://github.com/pdrozdowski/TSPLib.Net), because the official site was unreachable in December 2026. TSPLIB doesn't state a license, so the default instance of each problem is a small one that we made up. Capacitated vehicle routing also uses instances from OR-Library, which have the MIT license (see [OR-Library](../or_library/README.md)).

## Problems

| Problem | Model type |
|---|---|
| [Symmetric TSP](symmetric_tsp/README.md) | MIP |
| [Asymmetric TSP](asymmetric_tsp/README.md) | MIP |
| [Hamiltonian cycle](hamiltonian_cycle/README.md) | MIP |
| [Sequential ordering](sequential_ordering/README.md) | MIP |
| [Capacitated vehicle routing](capacitated_vehicle_routing/README.md) | MIP |

Symmetric TSP also has a second program, `subtour_elimination.py`, which solves a MIP. The default run is the run without arguments, `uv run python tsplib/<problem>/gamspy_model.py`, which solves the default instance. This instance is in the repo. We checked it with GAMSPy 1.31.1 and its demo license, which allows 2,000 variables and 2,000 constraints for linear models and 1,000 for others. The default run fits this license for all 5 problems. The README of each problem says which instances need a full license.

## References

1. G. Reinelt, ["TSPLIB—A Traveling Salesman Problem Library"](https://doi.org/10.1287/ijoc.3.4.376), *ORSA Journal on Computing* 3 (1991), 376–384.
