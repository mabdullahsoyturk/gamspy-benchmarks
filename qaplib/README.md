# QAPLIB

[QAPLIB](https://coral.ise.lehigh.edu/data-sets/qaplib/) is a library of quadratic assignment problems, with the best known cost of each instance [1].

This folder has a GAMSPy model for its problem, which checks its result against the best known value. Its README has the formulation, the results and the sources.

## Data and license

The instances are downloaded from [a copy on GitHub](https://github.com/samiran-kawtikwar/QAPLIB-instances), which is under the [Apache License 2.0](DATA_LICENSE). QAPLIB's page of instances doesn't state a license.

## Problems

| Problem | Model type |
|---|---|
| [Quadratic assignment](quadratic_assignment/README.md) | MIQCP |

The problem also has a second program, `linearized.py`, which solves a MIP. The default run is the run without arguments, `uv run python qaplib/quadratic_assignment/gamspy_model.py`, which solves the default instance. This instance is in the repo. We checked it with GAMSPy 1.31.1: it fits the demo license, which allows 2,000 variables and 2,000 constraints for linear models and 1,000 for others. The README of the problem says which instances need a full license.

## References

1. R. E. Burkard, S. E. Karisch and F. Rendl, ["QAPLIB – A Quadratic Assignment Problem Library"](https://doi.org/10.1023/A:1008293323270), *Journal of Global Optimization* 10 (1997), 391–403.
